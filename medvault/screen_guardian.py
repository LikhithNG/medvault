"""The Guardian's panel on the Card screen: this week, written for the family member on the card.

Everything on it comes from guardian.report, which is plain code over the patient's own
dose log, stock and records. The patient reads it here first and sends it themselves -
the panel has a download and a copy box, and no button that sends anything.
"""
import re

import streamlit as st

import agentsui
import guardian
import ui
from session import local_now, my_id, vault

_TONE_BY_SHARE = ((0.9, "ok"), (0.7, "warn"))   # share of doses marked taken -> card tone


def _tone(taken, scheduled):
    """Green from 90% marked, amber from 70%, red below. Marked, not taken: see guardian.py."""
    if not scheduled:
        return "ok"
    share = taken / scheduled
    return next((tone for floor, tone in _TONE_BY_SHARE if share >= floor), "bad")


def _who(rep):
    g = rep["guardian"]
    if not g:
        return None
    return g["name"] + (f" ({g['relation']})" if g.get("relation") else "")


def _doses_card(rep):
    d = rep["doses"]
    rows = "".join(
        f"<div class='b'>{ui.esc(name)}: <b>{c['taken']}</b> taken"
        + (f" · {c['missed']} not marked" if c["missed"] else "")
        + (f" · {c['skipped']} skipped" if c["skipped"] else "") + "</div>"
        for name, c in sorted(d["per_med"].items()))
    gaps = "".join(f"<div class='b'>Not marked: {ui.esc(u['med'])} at {ui.esc(u['at'])} on "
                   f"{u['day']:%a %-d %b}</div>" for u in d["unmarked"][-4:])
    return (f"<div class='hit {_tone(d['taken'], d['scheduled'])} ag-in'>"
            f"<span class='amt'>{d['taken']}/{d['scheduled']}</span>"
            f"<div class='h'>{ui.esc(guardian.headline(rep))}</div>{rows}{gaps}</div>")


def _list_card(title, items, tone, empty):
    body = "".join(f"<div class='b'>{ui.esc(i)}</div>" for i in items) or \
        f"<div class='b'>{ui.esc(empty)}</div>"
    return f"<div class='hit {tone if items else 'ok'} ag-in'><div class='h'>{ui.esc(title)}" \
           f"</div>{body}</div>"


def guardian_panel():
    """The week the patient's records describe, ready for them to send to their family."""
    con = vault()
    rep = guardian.report(con, my_id(), local_now())
    who = _who(rep)
    st.markdown(agentsui.heading(ui.section("This week, for your family"), "Guardian"),
                unsafe_allow_html=True)
    st.markdown(ui.hint(f"A weekly update for {ui.esc(who)}, from your own dose log and records."
                        if who else "A weekly update for the person on your emergency card.",
                        "Doses nobody tapped are 'not marked', not 'missed' — they were often "
                        "taken. No AI model is involved, nothing here judges your health, and "
                        "nothing is sent until you send it yourself."),
                unsafe_allow_html=True)
    if not who:
        st.markdown(ui.empty("Add an emergency contact to your card above and the Guardian "
                             "will write this week's update for them."), unsafe_allow_html=True)
    st.markdown(_doses_card(rep), unsafe_allow_html=True)
    st.markdown(_list_card("Supplies", [s["text"] for s in rep["supplies"]],
                           "bad" if any(s["tone"] == "bad" for s in rep["supplies"]) else "warn",
                           "Nothing running low or expiring."), unsafe_allow_html=True)
    st.markdown(_list_card("To follow up", [i["title"] for i in rep["outstanding"]],
                           "bad" if any(i.get("tone") == "bad" for i in rep["outstanding"])
                           else "warn", "Nothing outstanding in your records."),
                unsafe_allow_html=True)
    st.markdown(_list_card(
        "Results flagged on the report",
        [f"{r['name']} {r['value']} {r['unit']} — printed {r['flag']}"
         + (f", range {r['range']}" if r["range"] else "") + f" · {r['day']:%-d %b}"
         for r in rep["results"]],
        "warn", "No result flagged this week."), unsafe_allow_html=True)
    filed = [f"{r.get('service_date') or ''} · {r['title']}" for r in rep["records"]]
    st.markdown(_list_card("Filed this week", filed, "ok", "Nothing new filed."),
                unsafe_allow_html=True)

    text = guardian.message(rep)
    first = re.sub(r"[^a-z0-9]+", "-", (rep["guardian"] or {}).get("name", "family")
                   .split()[0].lower()).strip("-") or "family"
    st.download_button(f"Download the update for {rep['guardian']['name'].split()[0]}"
                       if rep["guardian"] else "Download this week's update",
                       data=text, file_name=f"tallyguard-weekly-update-for-{first}.txt",
                       use_container_width=True, key="guardian_dl")
    with st.expander("Read it before you send it"):
        st.code(text, language=None)
