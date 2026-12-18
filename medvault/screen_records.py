#!/usr/bin/env python3
"""Adding a document, and the list of everything filed."""
import datetime
import re
import time
from itertools import groupby

import streamlit as st

import accounts
import agentsui
import ccda
import db
import lay_terms
import providers
import quota
import runtime
import screen_history
import screen_trends
import ui
import ui_kit as kit
from schema import KIND_ORDER, LAB_FIELDS, kind_label
from session import (ai_allowance, clinician_view, local_now, me, reader_ready, vault,
                     visible_owners, when)


def screen_add():
    """Upload a document, let it be read, confirm what was read, file it."""
    con = vault()
    ok, why = reader_ready()
    st.markdown(ui.section("Add a document"), unsafe_allow_html=True)
    st.caption("A photo of a prescription, a lab report PDF, a discharge summary — "
               "whatever you were handed. It is read once to pull out the details.")
    st.caption("Or the record file your patient portal lets you download (XML, sometimes "
               "called a C-CDA or a CCD): that is read here, with no AI.")
    st.markdown(ui.hint(*providers.notice("What you upload is sent to an AI reader."),
                        label="Where it goes"), unsafe_allow_html=True)
    standing = ai_allowance()

    # Keyed by how many documents this session has filed: filing moves the key on, and a
    # new key is a new, empty box. The filed photo used to stay in it under a live "Read
    # this document" - one click from a second read and a second copy of the record.
    up = st.file_uploader("Photo, PDF or record file", type=["jpg", "jpeg", "png", "webp", "pdf", "xml"],
                          label_visibility="collapsed",
                          key=f"doc_upload_{st.session_state.get('filed_count', 0)}")
    if not up:
        st.markdown(ui.empty("Nothing uploaded yet.<br>"
                             "On a phone this opens your camera."), unsafe_allow_html=True)
        return

    data = up.getvalue()
    if up.name.lower().endswith(".xml") or "xml" in (up.type or ""):
        _read_portal_file(up, data)
        check_and_file(con)
        return
    is_pdf = (up.type or "").endswith("pdf") or up.name.lower().endswith(".pdf")
    st.caption(f"{up.name} · {len(data)/1024:,.0f} KB")

    if not ok:
        st.error(f"**This document cannot be read yet**\n\nThe reader is not set up — {why}. "
                 f"Your file has not been stored anywhere.")
        return

    # Past today's allowance there is no button to press - but a document read before the
    # limit was reached can still be checked and filed below.
    clicked = not standing.refused and st.button("Read this document", type="primary",
                                                 use_container_width=True)
    # Taken before the model is asked, so a failed read still counts. The button was drawn
    # from a count read earlier, so another tab may have taken the last read since.
    if clicked and not quota.take(con, me()):
        st.warning(quota.note(quota.allowance(con, me())) or "No AI reads are left today.")
    elif clicked:
        from extract import read_document, pdf_text
        # The Reader at work, saying which step it is on, then replaced by what it read.
        slot = st.empty()
        def reading(step):
            slot.markdown(agentsui.working("Reader", "Reading your document", step),
                          unsafe_allow_html=True)
        reading("Opening it…")
        started = time.perf_counter()
        text, note = (None, None)
        with runtime.span("Reader", trace=con) as span:
            if is_pdf:
                import io as _io
                text, note = pdf_text(_io.BytesIO(data))
            if is_pdf and text:
                reading(f"Read the text layer · {note}")
                rec, meta = read_document(text=text, deadline=span.left())
            else:
                reading("Looking at the page — a photograph takes a few seconds")
                rec, meta = read_document(image=(up.type or "image/jpeg", data),
                                          deadline=span.left())
            span.saw(meta)
        slot.empty()
        st.session_state["draft_took"] = agentsui.took(time.perf_counter() - started)

        if not meta.get("ok"):
            st.error("**That document could not be read just now**\n\nThe reading service "
                     "did not answer. Nothing was stored. Try again in a moment.")
            st.markdown(ui.hint("", ui.safe(str(meta.get("error"))[:160]),
                                label="Technical detail"), unsafe_allow_html=True)
            return

        st.session_state["draft"] = rec
        st.session_state["draft_file"] = (up.name, up.type, data)
        st.session_state["draft_model"] = meta.get("model")
        # Drawn again from the top, so the count above, and whether there is still a
        # button to press, include the read just taken.
        st.rerun()

    check_and_file(con)


def _read_portal_file(up, data):
    """A patient portal's own record file: read here, with no AI and no read used up."""
    st.caption(f"{up.name} · {len(data)/1024:,.0f} KB · a record file from a patient portal")
    if not st.button("Read this record file", type="primary", use_container_width=True):
        return
    try:
        draft = ccda.read(data)
    except ValueError as problem:
        st.error(f"**That file could not be read**\n\n{problem}. Nothing was stored.")
        return
    st.session_state.update(draft=draft, draft_file=(up.name, up.type or "text/xml", data),
                            draft_model=ccda.READER, draft_took=None)
    st.rerun()


# A first word that names a family, not a medicine: Vitamin D is not Vitamin B12, and
# insulin glargine is not insulin lispro, so for these the second word counts too.
_FAMILY_WORDS = {"vitamin", "insulin", "iron", "calcium", "magnesium", "potassium", "sodium",
                 "zinc", "omega", "fish", "folic", "ferrous", "aspirin"}


def _drug(name):
    """Which medicine a name is, for the purpose of a reminder: its first word, letters
    only, so "Fluticasone propionate 110 MCG" and "Fluticasone inhaler" are one. "" for a
    name with no letters, which matches nothing."""
    words = [w for w in (re.sub(r"[^a-z]", "", w.casefold()) for w in (name or "").split()) if w]
    if not words:
        return ""
    return " ".join(words[:2]) if words[0] in _FAMILY_WORDS and len(words) > 1 else words[0]


def _already_listed(con, owner_id, meds):
    """A portal file lists every current medicine, including ones already filed from a
    prescription, and a second copy rings a second reminder for the same tablet. Those
    are held back unless the patient ticks one as a different medicine."""
    current = {_drug(m["name"]): m["name"] for m in db.list_medications(con, active_only=True, owner_id=owner_id)}
    current.pop("", None)
    # By position, not by value: a file listing one medicine twice has two equal entries,
    # and ticking one used to file both.
    repeats = [i for i, m in enumerate(meds) if m.get("active") is not False and _drug(m["name"]) in current]
    if not repeats:
        return meds
    st.markdown(ui.section("Already on your list"), unsafe_allow_html=True)
    st.caption("Not filed again, so you are not reminded twice. Tick one only if it is a different medicine.")
    kept = set()
    for n, i in enumerate(repeats):
        m = meds[i]
        st.markdown(f"<div class='med stopped'><div class='n'>{ui.esc(m['name'])}</div><div class='d'>"
                    f"on your list as {ui.esc(current[_drug(m['name'])])}</div></div>", unsafe_allow_html=True)
        if st.checkbox("File this one too", value=False, key=f"repeat_{n}"):
            kept.add(i)
    return [m for i, m in enumerate(meds) if i not in repeats or i in kept]


def _card_choices(draft):
    """The allergies and problems a portal file lists, and whether to add each to the card."""
    chosen = {}
    if draft.get("allergies") or draft.get("problems"):
        st.markdown(ui.section("For your card"), unsafe_allow_html=True)
    for field, key, items, what in (("allergies", "portal_allergies", draft.get("allergies"), "allergies"),
                                    ("conditions", "portal_problems", draft.get("problems"), "conditions")):
        if not items:
            continue
        st.markdown(f"<div class='med'><div class='n'>{what.capitalize()} in this file</div>"
                    f"<div class='d'>{ui.esc(', '.join(items))}</div></div>", unsafe_allow_html=True)
        if st.checkbox(f"Add these {what} to my card", value=True, key=key):
            chosen[field] = items
    return chosen


def _add_to_card(con, owner_id, chosen):
    """Each chosen item added to the card's own list, once; nothing typed there is removed."""
    if not chosen:
        return
    card = db.get_profile(con, owner_id)
    db.save_profile(con, owner_id, {field: ccda.merged(card.get(field), items) for field, items in chosen.items()})


def check_and_file(con):
    """What the Reader read, laid out to be corrected, and the button that files it."""
    draft = st.session_state.get("draft")
    if not draft:
        return

    took = st.session_state.get("draft_took")
    st.markdown(agentsui.heading(ui.section("Check this before filing"), "Reader",
                                 f"read in {took}" if took else ""),
                unsafe_allow_html=True)
    portal = st.session_state.get("draft_model") == ccda.READER
    if portal:
        st.caption("Copied from your patient portal's own file, not read by an AI. Check it "
                   "anyway — it is your record.")
    else:
        st.caption("Read off the page by a model. Correct anything it got wrong — it is your "
                   "record, and a wrong dose is worse than no dose.")
    c1, c2 = st.columns(2)
    kind = c1.selectbox("Type", KIND_ORDER, index=KIND_ORDER.index(draft["kind"]),
                        format_func=kind_label)
    sdate = c2.text_input("Date on the document", draft.get("service_date") or "",
                          placeholder="not printed")
    title = st.text_input("Title", draft.get("title") or "")
    provider = st.text_input("Hospital or doctor", draft.get("provider") or "")
    summary = st.text_area("Summary", draft.get("summary") or "", height=90)

    labs = draft.get("lab_results") or []
    if labs:
        st.markdown(ui.section(f"Results found · {len(labs)}"), unsafe_allow_html=True)
        if portal:
            st.caption("Copied from the file, not read by an AI. Delete a row that should not "
                       "be filed.")
        else:
            st.caption("Read by an AI. Fix any value that does not match the page, and delete "
                       "a row that is not a result.")
        labs = _edited_results(labs, extra=("taken_on", "code") if portal else ())

    meds = draft.get("medications") or []
    if meds:
        st.markdown(ui.section(f"Medicines found · {len(meds)}"), unsafe_allow_html=True)
        for m in meds:
            bits = " · ".join(ui.esc(x) for x in (m.get("dose"), m.get("frequency"),
                                                   m.get("duration")) if x)
            done = m.get("active") is False
            st.markdown(f"<div class='med{' stopped' if done else ''}'><div class='n'>{ui.esc(m['name'])}"
                        + ("<span class='pill off'>Finished</span>" if done else "")
                        + f"</div><div class='d'>{bits or 'no dose printed'}</div></div>",
                        unsafe_allow_html=True)
    if portal:
        meds = _already_listed(con, me().get("id"), meds)
    chosen = _card_choices(draft) if portal else {}

    if st.button("File this record", type="primary", use_container_width=True):
        fname, fmime, fbytes = st.session_state["draft_file"]
        filer = me()
        clinical = accounts.is_verified_clinician(filer)
        rid = db.add_record(con, kind=kind, title=title or "Untitled record",
                            service_date=sdate or None, provider=provider or None,
                            summary=summary or None, file_name=fname, file_mime=fmime,
                            file_bytes=fbytes, read_by=st.session_state.get("draft_model"),
                            provenance="CLINICAL" if clinical else "SELF",
                            owner_id=filer.get("id"),
                            verified_by=filer.get("id") if clinical else None)
        for m in meds:
            db.add_medication(con, rid, m)
        db.add_lab_results(con, rid, labs)
        _add_to_card(con, filer.get("id"), chosen)
        for k in ("draft", "draft_file", "draft_model", "draft_took"):
            st.session_state.pop(k, None)
        st.session_state["filed_count"] = st.session_state.get("filed_count", 0) + 1
        ui.flash(f"Filed “{title or 'Untitled record'}”"
                 + (f" and added {len(meds)} medicine(s)" if meds else "")
                 + (f" with {len(labs)} result(s)" if labs else "")
                 + (", and updated your card" if chosen else "") + ".")
        st.rerun()


def _edited_results(labs, extra=()):
    """The Reader's results as a table the patient can correct before filing. A misread
    value could otherwise only be fixed by deleting the whole record. `extra` carries the
    columns only a portal file has - each result's own date and code - through the edit."""
    columns = (*LAB_FIELDS, *extra)
    edited = st.data_editor([{k: t.get(k) for k in columns} for t in labs],
                            num_rows="dynamic", use_container_width=True, hide_index=True,
                            key=f"labs_{st.session_state.get('filed_count', 0)}")
    if hasattr(edited, "to_dict"):
        edited = edited.to_dict("records")

    def text(v):
        v = "" if v is None or v != v else str(v).strip()     # v != v: a NaN cell
        return v or None
    rows = [{k: text(row.get(k)) for k in columns} for row in (edited or [])]
    return [row for row in rows if row["name"] and row["value"]]


def _month(r):
    """"December 2026" for a record dated in it, or "Undated"."""
    try:
        return datetime.date.fromisoformat((r.get("service_date") or "")[:10]).strftime("%B %Y")
    except ValueError:
        return "Undated"


def _dated(r):
    """15 Dec 2026 for a printed date, else what `when` says (an added-on date, or none)."""
    try:
        return datetime.date.fromisoformat((r.get("service_date") or "")[:10]).strftime("%-d %b %Y")
    except ValueError:
        return ui.esc(when(r))


def _record_card(r, results):
    """One record: an icon for its kind, the badge for who stands behind it, what it says."""
    kind = r["kind"] if r["kind"] in kit.KIND_ICON else "other"
    why = accounts.PROVENANCE.get(r.get("provenance") or "SELF", accounts.PROVENANCE["SELF"])[1]
    return (f"<div class='mv-rec'><div class='mv-ic k-{kind}'>{kit.icon(kit.KIND_ICON[kind], 20)}</div>"
            f"<div class='body'><div class='top'><span class='kind'>{kind_label(kind)}</span>"
            f"{ui.provenance_badge(r)}<span class='when'>{_dated(r)}</span></div>"
            f"<div class='title'>{ui.safe(r['title'])}</div>"
            + (f"<div class='who'>{ui.safe(r['provider'])}</div>" if r.get("provider") else "")
            + (f"<div class='sum'>{ui.safe(r['summary'])}</div>" if r.get("summary") else "")
            + ui.lab_rows(results.get(r["id"]), r.get("read_by"))
            + f"<div class='provwhy'>{why}</div>"
            + ("" if r.get("file_size") else "<div class='nofile'>No original attached</div>")
            + "</div></div>")


def _record(con, r, results):
    """A record's card with its own buttons inside it."""
    with st.container(key=f"mv-rec-{r['id']}"):
        st.markdown(_record_card(r, results), unsafe_allow_html=True)
        if clinician_view():
            if r.get("file_size"):
                _open_original(con, r, st)
            return
        if st.session_state.get("confirm_delete") == r["id"]:
            _confirm_delete(con, r)
            return
        left, right = st.columns([3, 1])
        if r.get("file_size"):
            _open_original(con, r, left)
        if right.button("Delete", key=f"del{r['id']}", icon=":material/delete:",
                        use_container_width=True):
            st.session_state["confirm_delete"] = r["id"]
            st.rerun()


def _overview(con, groups):
    """Three figures above the list: records, tests tracked, and who they came from."""
    everything = db.list_records(con, owner_ids=visible_owners())
    providers_seen = {(r.get("provider") or "").split(",")[0].strip() for r in everything} - {""}
    st.markdown(kit.stat_row([(len(everything), "records filed"),
                              (len(groups), "tests tracked over time"),
                              (len(providers_seen), "doctors and clinics")]),
                unsafe_allow_html=True)


def screen_records():
    con = vault()
    st.markdown(ui.section("Your records"), unsafe_allow_html=True)
    groups = screen_trends.tracked(con)
    _overview(con, groups)
    counts = db.counts_by_kind(con, owner_ids=visible_owners())
    options = ["all"] + [k for k in KIND_ORDER if counts.get(k)]
    find, pick = st.columns([3, 2])
    q = find.text_input("Search", placeholder="tinnitus, amoxicillin, Lahey…",
                        label_visibility="collapsed")
    kind = pick.selectbox("Type", options, label_visibility="collapsed",
                          format_func=lambda k: ("Everything" if k == "all"
                                                 else f"{kind_label(k)} ({counts.get(k,0)})"))
    rows = db.list_records(con, kind=None if kind == "all" else kind, query=q or None,
                           owner_ids=visible_owners())
    also = lay_terms.expand(q)[1:] if q else []
    if also:
        st.caption("Also searched for: " + ", ".join(also))
    if not q:
        screen_trends.results_over_time(con, groups)
        # one person's medicines over time; a clinician with several patients reviews
        # each in their own vault
        owners = visible_owners()
        if len(owners) == 1:
            screen_history.medication_history(con, owners[0], local_now().date())
    results = db.lab_results_by_record(con, visible_owners())

    if not rows:
        # An empty list should say what to do next, not only that it is empty.
        if q:
            message = (f"Nothing matches “{ui.safe(q)}”.<br>Try a medicine, a hospital or "
                       f"a word from the summary.")
        elif clinician_view():
            message = ("No records yet.<br>They appear when a patient adds you to their "
                       "care team.")
        else:
            message = ("Nothing filed yet.<br>Use <b>Add</b> to photograph a prescription "
                       "or upload a report.")
        st.markdown(ui.empty(message), unsafe_allow_html=True)
        return

    st.markdown(ui.section(f"Timeline · {len(rows)}"), unsafe_allow_html=True)
    for month, group in groupby(rows, key=_month):
        group = list(group)
        st.markdown(f"<div class='mv-month'>{month}<em>{len(group)}</em></div>",
                    unsafe_allow_html=True)
        for r in group:
            _record(con, r, results)


def _open_original(con, r, where):
    full = db.get_record(con, r["id"])
    where.download_button("Open the original", data=full["file_bytes"],
                          file_name=full["file_name"] or "record",
                          mime=full["file_mime"] or "application/octet-stream",
                          key=f"dl{r['id']}", icon=":material/description:",
                          use_container_width=True)


def _confirm_delete(con, r):
    """Deleting cannot be undone, so it asks first - the same two taps as removing a
    doctor - and says what else goes with the record before anything does."""
    meds = db.medicines_from(con, r["id"])
    also = (f" Its {meds} medicine{' comes' if meds == 1 else 's come'} off your card and "
            f"reminders too." if meds else "")
    st.markdown(f"<div class='ask'>Delete “{ui.safe(r['title'])}” for good? This cannot be "
                f"undone.{also}</div>", unsafe_allow_html=True)
    yes, no = st.columns(2)
    if yes.button("Yes, delete it", key=f"dly{r['id']}", use_container_width=True):
        deleted = db.delete_record(con, r["id"], owner_id=me().get("id"))
        st.session_state.pop("confirm_delete", None)
        ui.flash(f"Deleted “{r['title']}”." if deleted
                 else "That record could not be deleted - it is not in your family file.")
        st.rerun()
    if no.button("Keep it", key=f"dln{r['id']}", use_container_width=True):
        st.session_state.pop("confirm_delete", None)
        st.rerun()
