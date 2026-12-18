#!/usr/bin/env python3
"""The Records screen's medication history: the Historian's work, drawn.

One row per medicine the records name - where it stands now, how it began, how its
strength changed - and under it every entry in the records, each with the record it came
from and the words it was read out of. The same history the Companion is handed, so what
the patient sees and what the bot answers from cannot drift apart.
"""
import datetime

import streamlit as st

import agentsui
import db
import history
import ui
import ui_kit as kit

STATUS_CHIP = {"taking": ("Taking now", "ok"), "ended": ("Course ended", "mute"),
               "stopped": ("Stopped", "mute"), "mentioned": ("Named in a note", "mute")}
ACTION_WORD = {"started": "Started", "continued": "Continued", "increased": "Increased",
               "decreased": "Decreased", "stopped": "Stopped", "prescribed": "Prescribed",
               "mentioned": "Mentioned"}


def _day(iso):
    """ "2025-11-04" -> "4 Nov 2025". A date the calendar cannot read is shown as written."""
    try:
        d = datetime.date.fromisoformat(str(iso)[:10])
    except (TypeError, ValueError):
        return ui.esc(iso) or "Undated"
    return f"{d.day} {d:%b %Y}"


def _began(m):
    when = f"<b>{_day(m['first']['date'])}</b>"
    return {"started": f"Started {when}",
            "already": f"In your records since {when}, already being taken then",
            "prescribed": f"First prescribed {when}"}.get(m["began"], f"First named {when}")


def _strengths(m):
    doses = m["doses"]
    if not doses:
        return ""
    if len(doses) == 1:
        return f" · {ui.esc(doses[0]['dose'])}"
    path = " → ".join(ui.esc(d["dose"]) for d in doses)
    return f" · {path} <span class='since'>(since {_day(doses[-1]['date'])})</span>"


def _entry(e):
    act = ACTION_WORD.get(e["action"], e["action"].capitalize())
    dose = f" · {ui.esc(e['dose'])}" if e.get("dose") else ""
    quote = f"<q>{ui.esc(e['quote'])}</q>" if e.get("quote") else ""
    return (f"<li class='{e['action']}'><span class='when'>{_day(e['date'])}</span> "
            f"<span class='act'>{act}{dose}</span> "
            f"<span class='src'>· {ui.esc(e.get('title') or 'a record')}</span>{quote}</li>")


def _row(m):
    label, tone = STATUS_CHIP[m["status"]]
    n = len(m["events"])
    entries = "".join(_entry(e) for e in m["events"])
    return (f"<div class='mv-hist {m['status']}'><div class='mv-ic'>{kit.icon('pill', 18)}</div>"
            f"<div class='body'><div class='top'><span class='n'>{ui.esc(m['name'])}</span>"
            f"{kit.chip(label, tone)}</div>"
            f"<div class='d'>{_began(m)}{_strengths(m)}</div>"
            f"<details><summary>{n} {'entry' if n == 1 else 'entries'} in your records"
            f"</summary><ol class='mv-tl'>{entries}</ol></details></div></div>")


@st.cache_data(ttl=600, max_entries=64, show_spinner=False)
def _timeline(_con, owner_id, version, today_iso):
    """The history, read again only when this owner's records or medicines change (or the
    day does). The Records screen reruns on every click; reading every record's text on
    each of them was four round trips to the hosted database. Keyed on the owner, so one
    account's history is never served to another."""
    return history.timeline(_con, owner_id, today=datetime.date.fromisoformat(today_iso))


def medication_history(con, owner_id, today):
    """The panel. Draws nothing for a vault whose records name no medicine."""
    line = _timeline(con, owner_id, db.history_version(con, owner_id), today.isoformat())
    if not line:
        return
    with st.container(key="mv-panel-history"):
        st.markdown(agentsui.heading(ui.section(f"Medication history · {len(line)}"),
                                     "Historian"), unsafe_allow_html=True)
        st.markdown(ui.hint("Read out of every record you have filed, without AI.",
                            "Each line is a sentence in one of your records: a visit plan "
                            "that says start, continue or increase, or a prescription you "
                            "filed. The first date is the first time a medicine appears in "
                            "your records, which is not always the day it was begun.",
                            label="How this is worked out"), unsafe_allow_html=True)
        st.markdown("".join(_row(m) for m in line), unsafe_allow_html=True)
