#!/usr/bin/env python3
"""The Guardian: the week a patient's own records describe, written for their family.

Three promises are tested. It counts the same week the Medicines screen shows, from the
same dose log. It never calls an unmarked dose "missed" or judges anybody's health. And
it reports only what is in the window: an old flagged result is not this week's news.
"""
import datetime
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "medvault"))

import accounts   # noqa: E402
import db         # noqa: E402
import doselog    # noqa: E402
import guardian   # noqa: E402

NOW = datetime.datetime(2026, 12, 19, 7, 0)       # before the day's first dose
WEEK = [datetime.date(2026, 12, 13) + datetime.timedelta(days=i) for i in range(6)]
JUDGING = ("missed", "dangerous", "worrying", "you should", "non-compliant", "failed to")


def world(contact=True, stock=14):
    con = db.connect(tempfile.mktemp(suffix=".db"))
    pat, _ = accounts.create(con, email="pat@example.com", password="12345678",
                             role="patient", display_name="Frank Demo")
    profile = {"full_name": "Frank Demo"}
    if contact:
        profile |= {"emergency_name": "Sarah Demo", "emergency_relation": "daughter",
                    "emergency_phone": "+1 617 555 0100"}
    db.save_profile(con, pat["id"], profile)
    rx = db.add_record(con, kind="prescription", title="Metformin", service_date="2026-12-01",
                       owner_id=pat["id"])
    med = db.add_medication(con, rx, {"name": "Metformin", "dose": "1 tablet",
                                      "frequency": "twice daily", "reason": "diabetes"})
    doselog.set_stock(con, med, pat["id"], stock=stock, per_dose=1)
    for day in WEEK:
        for at in ("08:00", "20:00"):
            if (day.day, at) == (15, "20:00"):
                continue                                   # nobody tapped this one
            status = "skipped" if (day.day, at) == (16, "08:00") else "taken"
            doselog.record_dose(con, med, day.isoformat(), at, status, pat["id"])
    return con, pat


def test_the_week_is_counted_from_the_dose_log():
    con, pat = world()
    rep = guardian.report(con, pat["id"], NOW)
    d = rep["doses"]
    assert (d["scheduled"], d["taken"], d["skipped"], d["missed"]) == (12, 10, 1, 1)
    assert d["per_med"]["Metformin"] == {"taken": 10, "skipped": 1, "missed": 1}
    assert [(u["day"].day, u["at"]) for u in d["unmarked"]] == [(15, "20:00")]


def test_doses_still_to_come_today_are_not_counted():
    con, pat = world()
    rep = guardian.report(con, pat["id"], NOW)
    assert rep["doses"]["until"] == NOW.date()
    assert rep["doses"]["scheduled"] == 12           # the 19th's 08:00 dose has not happened


def test_the_headline_says_not_marked_never_missed():
    con, pat = world()
    line = guardian.headline(guardian.report(con, pat["id"], NOW))
    assert line == "10 of 12 scheduled doses marked taken this week (1 not marked, 1 skipped)."


def test_low_stock_is_reported_with_the_day_it_runs_out():
    con, pat = world(stock=14)                        # 10 taken leaves 4: two days' worth
    rep = guardian.report(con, pat["id"], NOW)
    assert any(s["med"] == "Metformin" and "4 tablets left" in s["text"]
               for s in rep["supplies"]), rep["supplies"]


def test_only_this_weeks_flagged_results_are_reported():
    con, pat = world()
    lab = db.add_record(con, kind="lab", title="Basic metabolic panel",
                        service_date="2026-12-15", owner_id=pat["id"])
    db.add_lab_results(con, lab, [
        {"name": "Potassium", "value": "5.6", "unit": "mmol/L", "reference_range": "3.5-5.1",
         "flag": "H", "code": "2823-3", "taken_on": "2026-12-15"},
        {"name": "Sodium", "value": "139", "unit": "mmol/L", "reference_range": "135-145",
         "flag": "", "code": "2951-2", "taken_on": "2026-12-15"}])
    old = db.add_record(con, kind="lab", title="Old panel", service_date="2026-10-01",
                        owner_id=pat["id"])
    db.add_lab_results(con, old, [
        {"name": "LDL", "value": "162", "unit": "mg/dL", "reference_range": "<100",
         "flag": "High", "code": "13457-7", "taken_on": "2026-10-01"}])
    rep = guardian.report(con, pat["id"], NOW)
    assert [(r["name"], r["flag"]) for r in rep["results"]] == [("Potassium", "H")]
    assert [r["title"] for r in rep["records"]] == ["Basic metabolic panel"]


def test_the_message_names_the_family_member_and_never_judges():
    con, pat = world()
    text = guardian.message(guardian.report(con, pat["id"], NOW))
    assert text.startswith("Weekly update for Frank Demo")
    assert "Hi Sarah," in text
    assert "Not marked: Metformin at 20:00 on Tue 15 Dec" in text
    assert "call 911 first" in text
    low = text.lower()
    for word in JUDGING:
        assert word not in low, word


def test_without_an_emergency_contact_the_report_still_works():
    con, pat = world(contact=False)
    rep = guardian.report(con, pat["id"], NOW)
    assert rep["guardian"] is None
    text = guardian.message(rep)
    assert "Hi " not in text and "MEDICINES" in text


def test_an_empty_vault_has_nothing_scheduled():
    con = db.connect(tempfile.mktemp(suffix=".db"))
    pat, _ = accounts.create(con, email="new@example.com", password="12345678",
                             role="patient", display_name="New")
    rep = guardian.report(con, pat["id"], NOW)
    assert guardian.headline(rep) == "No scheduled doses this week."
    assert rep["supplies"] == [] and rep["results"] == [] and rep["records"] == []


if __name__ == "__main__":
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn(); print(f"  pass · {name}"); n += 1
    print(f"{n} passed")
