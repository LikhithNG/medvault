#!/usr/bin/env python3
"""Seed the final-presentation patient, Frank Russo, and check that every agent says what the
demo needs it to say.

    .venv/bin/python tools/seed_final_demo.py --live              # the hosted database
    .venv/bin/python tools/seed_final_demo.py --db scratch.db     # a local file
    .venv/bin/python tools/seed_final_demo.py --live --verify     # check only; writes nothing
    .venv/bin/python tools/seed_final_demo.py --live --existing   # fill an account made on the
                                                                  # sign-up form; no password asked

You choose Frank's password: it is asked for in your own terminal and never shown or
stored. If the demo clinician (Dr. Priya Nair) is not in the database yet - a fresh local
file - her password is asked for too; on the hosted database she already exists from the
midterm and keeps the password she has. `--password-file` reads them from a file instead
(first line Frank's, second line the clinician's), for scripted local runs.

Writes only through the app's own functions, only adds, and refuses to run if Frank's
account already exists. Nothing here is a real person: see tools/frank_data.py.
"""
import argparse
import datetime
import getpass
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "medvault"))
sys.path.insert(0, str(ROOT / "tools"))

import frank_data as F   # noqa: E402

PRESENTATION = datetime.date(2026, 12, 19)
WEEK = 7


class AlreadySeeded(Exception):
    """Frank's account exists already. Nothing has been written."""


def _account_id(con, email):
    row = con.execute("SELECT id FROM accounts WHERE email = ?", (email,)).fetchone()
    return row["id"] if row else None


def ask_passwords(path=None, need_clinician=False):
    """Frank's password (and the clinician's, if she must be created), never echoed."""
    if path:
        lines = [l.strip() for l in pathlib.Path(path).read_text().splitlines() if l.strip()]
        if not lines or (need_clinician and len(lines) < 2):
            raise SystemExit(f"{path} needs Frank's password on line 1"
                             + (" and the clinician's on line 2." if need_clinician else "."))
        return {"patient": lines[0], "clinician": lines[1] if need_clinician else None}
    out = {"clinician": None}
    for role, label in (("patient", "Frank Russo"), ("clinician", "Dr. Priya Nair")):
        if role == "clinician" and not need_clinician:
            continue
        first = getpass.getpass(f"Choose a password for {label} (not shown): ")
        if first != getpass.getpass("Type it again: "):
            raise SystemExit("The two did not match. Nothing was written.")
        out[role] = first
    return out


def dose_plan(meds, today):
    """Every dose of the week before `today`, and today's morning, as (med, day, at, status).

    Doses in F.NOT_MARKED are left out (nobody tapped them); F.LEFT_FOR_LIVE stays open for
    the presenter to mark on the day.
    """
    import schedule
    out = []
    for back in range(WEEK, -1, -1):
        day = today - datetime.timedelta(days=back)
        for d in schedule.plan(meds, today=day)["doses"]:
            name, at = d["med"]["name"], d["at"]
            if back == 0 and (at > "12:00" or (name, at) in F.LEFT_FOR_LIVE):
                continue
            if (name, back, at) in F.NOT_MARKED:
                continue
            status = "skipped" if (name, back, at) in F.SKIPPED else "taken"
            out.append((d["med"], day, at, status))
    return out


def seed(con, pw, today=PRESENTATION):
    """Write Frank's vault. Raises AlreadySeeded, before writing anything, if he exists."""
    import accounts
    if _account_id(con, F.PATIENT["email"]):
        raise AlreadySeeded(F.PATIENT["email"])
    doctor_id = _account_id(con, F.CLINICIAN["email"])
    if not doctor_id:
        doctor, problem = accounts.create(
            con, email=F.CLINICIAN["email"], password=pw["clinician"], role="clinician",
            display_name=F.CLINICIAN["display_name"], npi_record=F.CLINICIAN["npi_record"])
        if problem:
            raise RuntimeError(f"clinician: {problem}")
        doctor_id = doctor["id"]
    patient, problem = accounts.create(con, email=F.PATIENT["email"], password=pw["patient"],
                                       role="patient", display_name=F.PATIENT["display_name"])
    if problem:
        raise RuntimeError(f"patient: {problem}")
    return fill(con, patient["id"], doctor_id, today)


def fill_existing(con, today=PRESENTATION):
    """Frank's vault, written into an account someone made on the sign-up form - so the
    password was typed there, by its owner, and this tool never sees it. Refuses an account
    that is missing, is not a patient, or already holds records."""
    import db
    pid, doctor_id = _account_id(con, F.PATIENT["email"]), _account_id(con, F.CLINICIAN["email"])
    if not pid:
        raise SystemExit(f"No account for {F.PATIENT['email']} yet: make it on the sign-up form first.")
    if not doctor_id:
        raise SystemExit(f"No account for {F.CLINICIAN['email']}: run without --existing to make her.")
    role = con.execute("SELECT role FROM accounts WHERE id = ?", (pid,)).fetchone()["role"]
    if role != "patient":
        raise SystemExit(f"{F.PATIENT['email']} is a {role} account, not a patient. Nothing was written.")
    if db.list_records(con, owner_id=pid, limit=1):
        raise SystemExit(f"{F.PATIENT['email']} already holds records. Nothing was written.")
    con.execute("UPDATE accounts SET display_name = ? WHERE id = ?", (F.PATIENT["display_name"], pid))
    return fill(con, pid, doctor_id, today)


def fill(con, pid, doctor_id, today=PRESENTATION):
    """The card, records, care team, confirmations, stock and dose log for account `pid`."""
    import careteam
    import db
    import doselog
    import schema
    db.save_profile(con, pid, F.PROFILE)
    for r in F.RECORDS:
        # Lab results arrive as the portal's own record file, which no AI reads.
        rid = db.add_record(con, kind=r["kind"], title=r["title"], service_date=r["date"],
                            provider=r["provider"], summary=r["summary"],
                            raw_text=r.get("raw_text"), owner_id=pid,
                            read_by=schema.PORTAL_READER if r.get("labs") else None)
        for m in r.get("meds", []):
            db.add_medication(con, rid, m)
        if r.get("labs"):
            db.add_lab_results(con, rid, r["labs"])
    _, problem = careteam.add(con, pid, F.CLINICIAN["email"])
    if problem:
        raise RuntimeError(f"care team: {problem}")
    for r in db.list_records(con, owner_id=pid, limit=100):
        if next(x for x in F.RECORDS if x["title"] == r["title"]).get("verified"):
            db.verify_record(con, r["id"], doctor_id, "Matches what our practice issued.")

    meds = db.list_medications(con, active_only=True, owner_id=pid)
    plan = dose_plan(meds, today)
    for med in meds:
        box = F.STOCK.get(med["name"], {})
        used = sum(1 for m, _, _, s in plan if m["id"] == med["id"] and s == "taken")
        doselog.set_stock(con, med["id"], pid, stock=box.get("left", 30) + used, per_dose=1,
                          refill_size=box.get("refill_size"), expires=box.get("expires"))
    for med, day, at, status in plan:
        doselog.record_dose(con, med["id"], day.isoformat(), at, status, pid)
    con.commit()
    return {"patient": pid, "clinician": doctor_id}


def _bill():
    import paste
    return paste.lines((ROOT / "samples" / "bills" / f"{F.BILL}.txt").read_text())


def check(con, today=PRESENTATION):
    """Everything the demo relies on, from the agents' own output. [] means ready."""
    import billchecks
    import careteam
    import crosscheck
    import datetime as dt
    import db
    import guardian
    import liaison
    import schema
    problems = []
    pid, cid = _account_id(con, F.PATIENT["email"]), _account_id(con, F.CLINICIAN["email"])
    if not pid or not cid:
        return ["a demo account is missing"]
    if schema.missing_essentials(db.get_profile(con, pid)):
        problems.append("the emergency card is missing essentials")
    records = db.list_records(con, owner_id=pid, limit=100)
    if len(records) != len(F.RECORDS):
        problems.append(f"{len(records)} records, expected {len(F.RECORDS)}")
    if pid not in [p["id"] for p in careteam.patients(con, cid)]:
        problems.append("the care team does not link Dr. Nair to Frank")

    titles = [i["title"] for i in liaison.update(con, pid, today)]
    for wanted in ("Amoxicillin-clavulanate against your recorded allergies",
                   "A follow-up from 15 December 2026 may be overdue"):
        if wanted not in titles:
            problems.append(f"the Liaison does not raise {wanted!r} (it raises {titles})")

    rep = guardian.report(con, pid, dt.datetime.combine(today, dt.time(13, 0)))
    if not rep["guardian"] or rep["guardian"]["name"] != "Sarah Russo":
        problems.append("the Guardian has no Sarah to write to")
    if not rep["doses"]["missed"] or not rep["doses"]["taken"]:
        problems.append(f"the Guardian's week is {guardian.headline(rep)}")
    if not any(s["med"] == "Metformin" for s in rep["supplies"]):
        problems.append("metformin is not running low")
    if not any(s["med"] == "Apixaban" for s in rep["supplies"]):
        problems.append("apixaban is not expiring soon")
    if [r["name"] for r in rep["results"]][:1] not in (["Potassium"], ["Creatinine"], ["eGFR"],
                                                        ["Glucose"]):
        problems.append(f"flagged results: {[r['name'] for r in rep['results']]}")

    lines = _bill()
    checked, _ = crosscheck.check_bill(lines, records)
    backed = {l["code"]: l["verdict"] for l in checked}
    if backed.get("72148") == "MATCHED":
        problems.append("the MRI line is backed by a record - it should not be")
    for code in ("99284", "70450", "80053", "85025"):
        if backed.get(code) != "MATCHED":
            problems.append(f"{code} is not backed by a record ({backed.get(code)})")
    if [f["code"] for _, f in billchecks.duplicates(lines)] != ["99284"]:
        problems.append("the duplicate ER visit is not flagged")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument("--db", help="a local SQLite file")
    where.add_argument("--live", action="store_true", help="the hosted database")
    parser.add_argument("--verify", action="store_true", help="check only; write nothing")
    parser.add_argument("--password-file", help="Frank's password, then the clinician's")
    parser.add_argument("--existing", action="store_true",
                        help="fill an account already made on the sign-up form; asks no password")
    parser.add_argument("--today", default=PRESENTATION.isoformat(),
                        help="the day the demo is given (YYYY-MM-DD)")
    args = parser.parse_args()
    today = datetime.date.fromisoformat(args.today)

    import db
    import store
    if args.live and not store.configured():
        raise SystemExit("--live, but no hosted database is configured in the environment.")
    con = db.connect() if args.live else db.connect(args.db)
    target = "the hosted database" if args.live else args.db
    if args.existing and not args.verify:
        ids = fill_existing(con, today)
        print(f"filled {target}: Frank {ids['patient']}, Dr. Nair {ids['clinician']}")
    elif not args.verify:
        if _account_id(con, F.PATIENT["email"]):
            raise SystemExit(f"Not seeded - Frank is already in {target}. Nothing was written.")
        pw = ask_passwords(args.password_file,
                           need_clinician=not _account_id(con, F.CLINICIAN["email"]))
        try:
            ids = seed(con, pw, today)
        except AlreadySeeded as e:
            raise SystemExit(f"Not seeded - already in {target}: {e}. Nothing was written.")
        print(f"seeded {target}: Frank {ids['patient']}, Dr. Nair {ids['clinician']}")
        print(f"Sign in as {F.PATIENT['email']} with the password you just chose.")
    failed = False
    for day in sorted({datetime.date.today(), today}):
        problems = check(con, day)
        print(f"check for {day}: " + ("everything the demo needs is there" if not problems
                                      else "; ".join(problems)))
        failed = failed or bool(problems)
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
