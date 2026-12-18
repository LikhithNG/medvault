#!/usr/bin/env python3
"""The Historian: every record searched, and each medicine's history laid out with the
record each fact came from.

Most of these run on Frank Russo's demo vault (tools/frank_data.py), seeded into a
throwaway database, because the questions they guard are the ones asked in the demo:
"how long has he been taking metformin?" was answered "since 20 Nov 2026" - the date of
his latest prescription - when his first visit, a year earlier, says "continue metformin".
"""
import datetime
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "medvault"))
sys.path.insert(0, str(ROOT / "tools"))

import accounts            # noqa: E402
import agents              # noqa: E402
import ask                 # noqa: E402
import db                  # noqa: E402
import history             # noqa: E402
import seed_final_demo     # noqa: E402

TODAY = datetime.date(2026, 12, 18)
_FRANK = {}


def frank():
    """(con, patient id, {record title: id}). Seeded once, then shared read-only."""
    if not _FRANK:
        con = db.connect(tempfile.mktemp(suffix=".db"))
        seed_final_demo.seed(con, {"patient": "test-only-1234", "clinician": "test-only-1234"},
                             today=TODAY)
        pid = seed_final_demo._account_id(con, "demousername@medvault-demo.test")
        ids = {r["title"]: r["id"] for r in db.list_records(con, owner_id=pid)}
        _FRANK.update(con=con, pid=pid, ids=ids)
    return _FRANK["con"], _FRANK["pid"], _FRANK["ids"]


def med(timeline, name):
    found = [m for m in timeline if m["name"].lower().startswith(name.lower())]
    assert found, f"{name} not in the timeline: {[m['name'] for m in timeline]}"
    return found[0]


def a_vault(email="h@example.com"):
    con = db.connect(tempfile.mktemp(suffix=".db"))
    acct, _ = accounts.create(con, email=email, password="12345678", role="patient")
    return con, acct["id"]


def a_note(con, owner, text, date="2025-01-10", title="Visit note", summary=None):
    return db.add_record(con, kind="visit", title=title, service_date=date, owner_id=owner,
                         raw_text=text, summary=summary)


# ---- reading a medicine's history out of the documents ---------------------

def test_a_medicine_continued_at_the_first_visit_was_already_being_taken_then():
    con, pid, ids = frank()
    m = med(history.timeline(con, pid, today=TODAY), "Metformin")
    assert m["first"]["date"] == "2025-11-04"
    assert m["first"]["record_id"] == ids["Annual wellness visit"]
    assert m["began"] == "already"     # "continue metformin" - begun before the records start
    assert m["status"] == "taking"


def test_a_dose_change_is_traced_from_the_start_to_the_latest_dose():
    con, pid, ids = frank()
    m = med(history.timeline(con, pid, today=TODAY), "Lisinopril")
    assert m["began"] == "started" and m["first"]["date"] == "2025-11-04"
    assert [(d["dose"], d["date"]) for d in m["doses"]] == [("10 mg", "2025-11-04"),
                                                            ("20 mg", "2026-11-20")]
    assert m["doses"][1]["record_id"] in (ids["Clinic visit: diabetes and blood pressure"],
                                          ids["Repeat prescriptions"])


def test_a_later_reference_back_to_a_change_is_not_a_change_of_its_own():
    """The repeat blood test says it was "ordered after lisinopril increase". That is the
    November increase being mentioned in December, not a second increase."""
    con, pid, ids = frank()
    m = med(history.timeline(con, pid, today=TODAY), "Lisinopril")
    later = [e for e in m["events"] if e["record_id"] == ids["Basic metabolic panel (repeat)"]]
    assert later and all(e["action"] == "mentioned" for e in later)
    assert sum(e["action"] == "increased" for e in m["events"]) == 1


def test_a_medicine_given_to_lower_a_risk_is_not_a_lowered_dose():
    """ "Started apixaban to lower stroke risk and metoprolol to slow the heart rate" - the
    'lower' there is a purpose, and must not read as a dose cut for metoprolol."""
    con, pid, ids = frank()
    line = history.timeline(con, pid, today=TODAY)
    for name in ("Apixaban", "Metoprolol"):
        m = med(line, name)
        assert m["began"] == "started", name
        assert m["first"]["date"] == "2026-04-02", name
        assert not any(e["action"] == "decreased" for e in m["events"]), name


def test_a_finished_medicine_is_said_to_be_stopped():
    con, pid, _ = frank()
    assert med(history.timeline(con, pid, today=TODAY), "Acetaminophen")["status"] == "stopped"


def test_a_course_is_current_until_its_last_day_then_ended():
    con, pid, _ = frank()
    assert med(history.timeline(con, pid, today=TODAY), "Amoxicillin")["status"] == "taking"
    after = med(history.timeline(con, pid, today=datetime.date(2027, 1, 5)), "Amoxicillin")
    assert after["status"] == "ended"


def test_every_event_names_the_record_it_came_from():
    con, pid, ids = frank()
    known = set(ids.values())
    for m in history.timeline(con, pid, today=TODAY):
        for e in m["events"]:
            assert e["record_id"] in known, (m["name"], e)


def test_the_words_of_a_plan_are_read_medicine_by_medicine():
    con, me = a_vault()
    a_note(con, me, "Plan: continue metformin 500 mg twice daily and atorvastatin 40 mg at "
                    "bedtime. Start warfarin 2.5 mg daily. Stop ibuprofen.")
    line = history.timeline(con, me, today=TODAY)
    assert med(line, "Metformin")["events"][0]["action"] == "continued"
    assert med(line, "Metformin")["doses"][0]["dose"] == "500 mg"
    assert med(line, "Atorvastatin")["doses"][0]["dose"] == "40 mg"
    warfarin = med(line, "Warfarin")
    assert warfarin["began"] == "started" and warfarin["doses"][0]["dose"] == "2.5 mg"
    assert med(line, "Ibuprofen")["status"] == "stopped"


def test_a_medicine_switched_away_from_in_a_note_is_still_found():
    """A previous medicine is often only ever named in a visit note - never on a
    prescription the patient filed. It must still be in the history."""
    con, me = a_vault()
    a_note(con, me, "Muscle aches on simvastatin. Discontinued simvastatin; started "
                    "rosuvastatin 10 mg nightly.")
    line = history.timeline(con, me, today=TODAY)
    assert med(line, "Simvastatin")["status"] == "stopped"
    assert med(line, "Rosuvastatin")["began"] == "started"


def test_a_stop_that_is_negated_is_not_a_stop():
    """ "Do not stop metformin" said "stopped" for a medicine the patient takes."""
    con, me = a_vault()
    rid = a_note(con, me, "Do not stop metformin. Continue metformin 500 mg twice daily.",
                 date="2026-05-01")
    db.add_medication(con, rid, {"name": "Metformin", "dose": "500 mg",
                                 "frequency": "twice daily"})
    m = med(history.timeline(con, me, today=TODAY), "Metformin")
    assert m["status"] == "taking"
    assert not any(e["action"] == "stopped" for e in m["events"])


def test_a_held_dose_is_not_a_stopped_medicine():
    con, me = a_vault()
    a_note(con, me, "Hold metformin the morning of the scan.")
    assert med(history.timeline(con, me, today=TODAY), "Metformin")["status"] == "mentioned"


def test_ordinary_words_are_not_read_as_a_dose_change():
    """ "up to 4 times a day" is a limit, and "lower back pain" is a place."""
    con, me = a_vault()
    a_note(con, me, "Take ibuprofen up to 4 times a day. Naproxen for lower back pain.")
    line = history.timeline(con, me, today=TODAY)
    for name in ("Ibuprofen", "Naproxen"):
        assert not any(e["action"] in ("increased", "decreased")
                       for e in med(line, name)["events"]), name


def test_a_change_records_the_new_strength_not_the_old_one():
    con, me = a_vault()
    a_note(con, me, "Started metformin 500 mg.", date="2025-01-10")
    a_note(con, me, "Metformin increased from 500 mg to 1000 mg.", date="2025-06-10")
    m = med(history.timeline(con, me, today=TODAY), "Metformin")
    assert [d["dose"] for d in m["doses"]] == ["500 mg", "1000 mg"]


def test_an_allergy_is_not_a_medicine_taken():
    con, me = a_vault()
    a_note(con, me, "Allergic to aspirin (wheeze). Start atorvastatin 20 mg.")
    names = [m["name"].lower() for m in history.timeline(con, me, today=TODAY)]
    assert "aspirin" not in names and "atorvastatin" in names


def test_an_undated_record_is_never_given_its_upload_date():
    con, me = a_vault()
    db.add_record(con, kind="visit", title="Old note", owner_id=me,
                  raw_text="Start warfarin 5 mg daily.")
    m = med(history.timeline(con, me, today=TODAY), "Warfarin")
    assert m["first"]["date"] == ""


def test_there_is_no_history_of_everybody():
    con, _ = a_vault()
    try:
        history.timeline(con, None, today=TODAY)
    except ValueError:
        return
    raise AssertionError("owner_id=None read every account's records")


def test_the_cache_key_changes_when_a_record_is_filed_or_a_medicine_finished():
    con, me = a_vault()
    before = db.history_version(con, me)
    rid = a_note(con, me, "Start metformin 500 mg.")
    mid = db.add_medication(con, rid, {"name": "Metformin", "dose": "500 mg"})
    filed = db.history_version(con, me)
    assert filed != before
    con.execute("UPDATE medications SET active = 0 WHERE id = ?", (mid,)); con.commit()
    assert db.history_version(con, me) != filed


def test_an_empty_vault_has_an_empty_history():
    con, me = a_vault()
    assert history.timeline(con, me, today=TODAY) == []


# ---- searching every record -------------------------------------------------

def test_a_plain_word_finds_the_record_that_uses_the_clinical_one():
    con, pid, ids = frank()
    top = [r["id"] for r in history.search(con, pid, "Has he ever been on an antibiotic?")][:3]
    assert ids["Urgent care: sinus infection"] in top or ids["Urgent care prescription"] in top


def test_a_drug_family_finds_its_members():
    con, pid, ids = frank()
    top = [r["id"] for r in history.search(con, pid, "anything in the penicillin family?")][:3]
    assert ids["Urgent care: sinus infection"] in top or ids["Urgent care prescription"] in top


def test_a_month_in_the_question_finds_the_records_from_that_month():
    con, pid, ids = frank()
    top = [r["id"] for r in history.search(con, pid, "What happened at the ER in March?")][:3]
    assert ids["Emergency department visit"] in top


def test_a_blood_thinner_finds_the_cardiology_records():
    con, pid, ids = frank()
    top = [r["id"] for r in history.search(con, pid, "When did his blood thinner start?")][:3]
    assert ids["Cardiology consult: atrial fibrillation"] in top


def test_the_oldest_record_is_searched_too():
    """The Companion was given the text of the newest eight documents only, so the first
    visit's plan - the oldest record - was never in front of it."""
    con, pid, ids = frank()
    top = [r["id"] for r in history.search(con, pid, "How long has he taken metformin?")][:3]
    assert ids["Annual wellness visit"] in top


def test_a_search_never_reaches_another_patients_records():
    con, me = a_vault("one@example.com")
    other, _ = accounts.create(con, email="two@example.com", password="12345678",
                               role="patient")
    a_note(con, other["id"], "Start metformin 500 mg daily.")
    assert history.search(con, me, "metformin") == []
    assert history.timeline(con, me, today=TODAY) == []


# ---- what the Companion is handed -------------------------------------------

def test_the_evidence_holds_the_oldest_plan_and_the_worked_history():
    con, pid, ids = frank()
    text, sources, found = history.evidence_pack(con, pid, "How long has he been taking "
                                                             "metformin?", today=TODAY)
    assert "MEDICATION HISTORY" in text
    assert "continue metformin 500 mg twice daily" in text
    assert ids["Annual wellness visit"] in sources
    assert ids["Annual wellness visit"] in found["matched"]
    assert found["searched"] == len(ids)
    # the worked history and the matching documents come before the long list, so a cut
    # for length takes the oldest headers, never the evidence
    assert text.index("MEDICATION HISTORY") < text.index("THEIR RECORDS")


def test_the_evidence_still_carries_the_card_and_every_record_header():
    con, pid, ids = frank()
    text, sources, _ = history.evidence_pack(con, pid, "what did the echo show?", today=TODAY)
    assert f"[record {ask.CARD_ID}]" in text
    for rid in ids.values():
        assert f"[record {rid}]" in text
        assert rid in sources


def test_the_answer_is_read_from_the_historians_evidence():
    import test_ask
    con, pid, ids = frank()
    reader = test_ask.FakeReader({"kind": "from_records", "records_used":
                                  [ids["Annual wellness visit"]],
                                  "answer": "Since at least 4 November 2025."})
    out = ask.answer(con, pid, "How long has he been taking metformin?", reader=reader)
    assert "continue metformin 500 mg twice daily" in reader.prompt
    assert "MEDICATION HISTORY" in reader.prompt
    assert out["kind"] == "from_records"
    assert out["searched"]["searched"] == len(ids)


def test_if_the_historian_fails_the_companion_still_answers_from_the_plain_pack():
    import test_ask
    con, pid, _ = frank()
    real = history.evidence_pack

    def broken(*args, **kwargs):
        raise RuntimeError("simulated")
    history.evidence_pack = broken
    try:
        reader = test_ask.FakeReader({"kind": "general", "records_used": [],
                                      "answer": "Metformin lowers blood sugar."})
        out = ask.answer(con, pid, "what is metformin for?", reader=reader)
    finally:
        history.evidence_pack = real
    assert out["kind"] == "general" and out["answer"]
    assert out["searched"] is None
    assert "THEIR RECORDS" in reader.prompt


def test_the_model_is_told_how_to_read_a_first_date():
    prompt = ask.PROMPT.format(context="", question="")
    assert "MEDICATION HISTORY" in prompt
    assert "third person" in prompt


def test_the_history_panel_draws_record_text_as_text_never_as_markup():
    """A quote is a sentence off a scanned page; it must not be able to add markup."""
    import screen_history
    con, me = a_vault()
    a_note(con, me, "Start metformin 500 mg daily <script>alert(1)</script>.",
           title="<img src=x onerror=alert(1)>")
    row = screen_history._row(history.timeline(con, me, today=TODAY)[0])
    assert "<script>" not in row and "<img" not in row
    assert "&lt;script&gt;" in row


def test_the_history_panel_says_how_each_medicine_began():
    import screen_history
    con, pid, _ = frank()
    rows = {m["name"]: screen_history._row(m) for m in history.timeline(con, pid, today=TODAY)}
    assert "already being taken then" in rows["Metformin"]
    assert "10 mg → 20 mg" in rows["Lisinopril"]
    assert "Stopped" in rows["Acetaminophen"]


def test_the_historian_is_registered_and_uses_no_model():
    h = agents.BY_NAME["Historian"]
    assert h["generative"] is False
    assert h["egress"] == ()
    assert callable(agents.resolve(h))


if __name__ == "__main__":
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn(); print(f"  pass · {name}"); n += 1
    print(f"{n} passed")
