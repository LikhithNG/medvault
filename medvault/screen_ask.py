#!/usr/bin/env python3
"""The Ask screen: the Liaison's list, and the Companion's answers."""
import time

import streamlit as st

import agentsui
import ask
import careteam
import db
import liaison
import providers
import quota
import runtime
import ui
import ui_kit as kit
from session import ai_allowance, me, my_id, reader_ready, vault


EXAMPLE_QUESTIONS = [
    "What is each of my medicines for?",
    "What did my last scan find?",
    "Why am I taking two antibiotics?",
    "Which medicines have I taken before, and when did each start?",
]


def _after_911(person):
    """Under every reply that says to call 911: the call itself one tap away, then the
    patient's own emergency contact. 911 comes first on purpose - the contact is who to
    tell, not who to call."""
    lines = f"<div class='sos'><a href='tel:911'>{kit.icon('phone', 15)}Tap to call 911</a></div>"
    if not person:
        return lines
    who = ui.esc(person["name"]) + (f" ({ui.esc(person['relation'])})" if person["relation"] else "")
    number = ui.esc(person["phone"]) or "no number on your card"
    if person["dial"]:
        number = f"<a href='tel:{person['dial']}'>{number}</a>"
    return lines + (f"<div class='sos'>After you call 911: {who}, {number} — the emergency "
                    f"contact on your card.</div>")


def _render_turn(turn, sos=None):
    """One question and its answer, with the badge that says where the answer came from.

    `sos` is liaison.emergency_contact for the signed-in patient, shown under each 911 line."""
    st.markdown(f"<div class='qa'><div class='bubble q ag-in'>{ui.safe(turn['q'])}</div>",
                unsafe_allow_html=True)
    a = turn.get("a") or {"kind": "error", "error": "no answer was given"}
    if a.get("kind") == "capped":
        # The 911 line comes first and is unconditional. The triage only knows the
        # phrasings it knows: "my dad is not breathing" once came back with nothing but
        # "AI unavailable" and an assurance that emergencies were still answered.
        st.markdown("<div class='bubble a'><span class='badge warn'>AI unavailable"
                    "</span><div><b>If this is an emergency, call 911</b> or your local "
                    f"emergency number.</div>{_after_911(sos)}<div>This question needs the "
                    "AI reader, and AI reads are not available right now — the note above "
                    "says why. For anything about a dose, ask whoever prescribed it or a "
                    "pharmacist.</div></div></div>", unsafe_allow_html=True)
        return
    if a.get("kind") == "error":
        # The 911 line first, as on the "AI unavailable" reply: the model is the second net
        # for emergencies the patterns miss, so when it does not answer, nothing caught it.
        st.markdown("<div class='bubble a'><span class='badge bad'>Could not answer</span>"
                    "<div><b>If this is an emergency, call 911</b> or your local emergency "
                    f"number.</div>{_after_911(sos)}<div>The reader did not respond. Nothing "
                    "was made up to fill the gap.</div></div></div>", unsafe_allow_html=True)
        st.caption(f"Reader said: {a.get('error')}")
        return

    label, tone = ask.KIND_LABEL.get(a["kind"], ("Answer", "warn")) \
        if a["kind"] != "emergency" else ("Call for help now", "bad")
    body = "".join(f"<p>{ui.safe(para)}</p>" for para in a["answer"].split("\n")
                   if para.strip())
    # the emergency answer, and any other reply that says to call 911 - a dose question's
    # fixed answer ends with one
    if a["kind"] == "emergency" or "911" in a["answer"]:
        body += _after_911(sos)
    srcs = ""
    if a.get("sources"):
        items = " · ".join(
            f"<b>{ui.safe(r.get('title'))}</b>"
            + ("" if r.get("kind") == "card"
               else f" ({ui.safe(r.get('service_date') or 'undated')})")
            for r in a["sources"].values())
        srcs = f"<div class='srcs'>Read out of: {items}</div>"
    # Who answered, and how long it took - the Companion's mark plays once as the answer
    # lands. An answer the model never gave (an emergency, a refused dose question) is
    # still the Companion's, so it is stamped the same way.
    who = agentsui.stamp("Companion", f"answered in {turn['took']}") if turn.get("took") else ""
    # and the search behind it, when there was one: every record read, not the newest few
    found = a.get("searched")
    if found:
        matched = len(found.get("matched") or [])
        who += agentsui.stamp("Historian", f"searched all {found['searched']} records · "
                                           f"{matched} matched the question")
    st.markdown(f"<div class='bubble a ag-in ag-i2'><span class='badge {tone}'>"
                f"{label}</span>{body}{srcs}{who}</div></div>", unsafe_allow_html=True)


def _ask_about(contact):
    """The number to ask on, from the patient's own card - see liaison.contact. A link a
    phone can dial, and nothing more: the app does not call, book or send anything."""
    if not contact:
        return ""
    return (f"<div class='b askon'>To ask about it: <a href='tel:{contact['dial']}'>"
            f"{kit.icon('phone', 14)}{ui.esc(contact['name'])}, {ui.esc(contact['phone'])}</a>"
            f" — the number on your card.</div>")


FINDING_TAG = {"bad": "Needs attention", "warn": "Worth checking", "ok": "For your records"}


def _finding(f):
    """One outstanding item as a card: how much it matters, what it is, and who to ask."""
    tone = f["tone"] if f["tone"] in FINDING_TAG else "warn"
    return (f"<div class='mv-find {tone} ag-in'><div class='mv-ic'>{kit.icon('alert')}</div>"
            f"<div><div class='tag'>{FINDING_TAG[tone]}</div>"
            f"<div class='h'>{ui.safe(f['title'])}</div>"
            f"<div class='b'>{ui.safe(f['body'])}</div>"
            f"{_ask_about(f.get('contact'))}</div></div>")


def screen_ask():
    """A bot for the paperwork, with the checkable things checked before it is asked."""
    con = vault()
    # One list, the Liaison's. It is the Companion's checks plus overdue follow-ups and
    # untimeable doses - showing both would put the same finding on screen twice, which
    # is the mistake this project has made three times already.
    findings = liaison.update(con, my_id())
    st.markdown(agentsui.heading(
        ui.section(f"Outstanding in your records · {len(findings)}"),
        "Liaison"), unsafe_allow_html=True)
    st.markdown(ui.hint("From your own records, by arithmetic — not a judgement about your "
                        "health.",
                        "No AI model is involved and nothing leaves this server. Each item "
                        "is something your own paperwork says and that has not been "
                        "followed up."), unsafe_allow_html=True)
    if not findings:
        st.markdown(ui.empty("Nothing outstanding.<br>No overdue follow-up, no duplicate "
                             "medicine, no finished course still marked current, nothing "
                             "that collides with your recorded allergies."),
                    unsafe_allow_html=True)
    for f in findings:
        st.markdown(_finding(f), unsafe_allow_html=True)

    doctors = careteam.team(con, my_id())
    if findings:
        if doctors:
            names = ", ".join(ui.safe(d.get("display_name") or d["email"]) for d in doctors)
            st.markdown(ui.hint(f"Your care team ({names}) sees this list when they sign in.",
                                "It is not sent to them. To make sure they read it, download "
                                "the message below and send it yourself."),
                        unsafe_allow_html=True)
        else:
            st.markdown(ui.hint("No clinician sees this yet.",
                                "Add your doctor to your care team on the Card screen, or "
                                "download the message below and send it yourself."),
                        unsafe_allow_html=True)
        st.download_button("Download this as a message to my doctor",
                           data=liaison.message(me(), findings),
                           file_name="medvault-update-for-my-doctor.txt",
                           icon=":material/download:", use_container_width=True)

    st.markdown(agentsui.heading(ui.section("Ask about your medicines and treatment"),
                                 "Companion"), unsafe_allow_html=True)
    ready, why = reader_ready()
    if not ready:
        st.info(f"Questions are switched off on this server ({why}). The checks above do "
                f"not need it and are complete.")
        return
    with st.container(key="mv-chat"):
        _companion(con)


def _companion(con):
    """The conversation, in one panel: who answers, the notes on where a question goes,
    the turns so far, the box, and three questions to start with."""
    st.markdown(f"<div class='mv-chat-h'><div class='av'>{kit.icon('chat', 19)}</div><div>"
                f"<b>Companion</b><span>Answers from your own records, and says when it is "
                f"general knowledge</span></div></div>", unsafe_allow_html=True)
    st.markdown(ui.hint(*providers.notice("Your question and the text of your records are "
                                          "sent to an AI reader to answer it."),
                        label="Where it goes"), unsafe_allow_html=True)
    st.markdown(ui.hint("It will not tell you to change a dose or judge what is safe for you.",
                        "It will not tell you to change a dose, judge whether something is "
                        "safe for you, or check drug interactions — it has no interaction "
                        "database and will not pretend otherwise.",
                        label="What it will not do"), unsafe_allow_html=True)
    ai_allowance()

    log = st.session_state.setdefault("ask_log", [])
    sos = liaison.emergency_contact(db.get_profile(con, my_id()))
    for turn in log:
        _render_turn(turn, sos)

    def run(question):
        slot = st.empty()
        slot.markdown(agentsui.working("Companion", "Reading your records",
                                       "Checking first whether this is a question a model "
                                       "should not answer at all"),
                      unsafe_allow_html=True)
        started = time.perf_counter()
        with runtime.span("Companion", trace=con) as span:
            # The read is taken only if the question gets as far as a model - never for
            # an emergency or a dose decision - and before the request, so a failed one
            # still counts.
            reply = span.saw(ask.answer(con, my_id(), question, deadline=span.left(),
                                        permit=lambda: quota.take(con, me())))
        st.session_state["ask_log"].append(
            {"q": question, "a": reply,
             "took": agentsui.took(time.perf_counter() - started)})
        slot.empty()
        st.rerun()

    with st.form("askform", border=False, clear_on_submit=True):
        box, send = st.columns([5, 1], vertical_alignment="bottom")
        q = box.text_input("Your question", key="ask_box", label_visibility="collapsed",
                           placeholder="Ask about a medicine, a result or a visit…")
        # q.strip(): a question of only spaces got no answer, and drawing "no answer"
        # raised on every rerun after.
        if send.form_submit_button("Ask", type="primary", use_container_width=True) and q.strip():
            run(q)

    if not log:
        st.caption("Or start with one of these:")
        with st.container(key="mv-examples", horizontal=True, gap="small"):
            for example in EXAMPLE_QUESTIONS:
                if st.button(example, key=f"ex{example[:12]}", width="content"):
                    run(example)
    elif st.button("Clear this conversation", icon=":material/refresh:", use_container_width=True):
        st.session_state["ask_log"] = []
        st.rerun()
