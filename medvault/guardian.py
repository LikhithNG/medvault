#!/usr/bin/env python3
"""The Guardian - Madison **Performance**: the week a patient's own records describe, carried
to the family member on their emergency card.

The midterm promised it in one line: "the Guardian keeps Sarah in the loop". Sarah is the
person keeping track from two states away, and what she needs is short: were the medicines
taken, is anything about to run out, is a follow-up overdue, did a result come back flagged,
and what was filed. Every one of those is already in the vault, so the Guardian computes
them and asks no model anything. It shares the Performance role with the Advocate and the
Liaison for the same honest reason they share it: it carries findings out to a third party.

**What it does not do.** It never judges health, never calls a missed dose dangerous, and
never sends anything by itself. A dose nobody marked is "not marked", because it was often
taken and nobody tapped. The patient reads the report first and sends it from their own
email, or downloads it - nothing leaves the server on the Guardian's say-so.

The doses come from the same functions the Medicines screen uses (schedule.plan, then
doses.board over the dose log), so the family is never told a different week from the one
the patient sees.
"""
import datetime
import re

import db
import doselog
import doses
import liaison
import schedule

WINDOW_DAYS = 7            # the report covers the last week, today included
FLAGGED = re.compile(r"^\s*(h|hh|high|l|ll|low|a|abnormal|critical)\b", re.I)


def _day(value):
    try:
        return datetime.date.fromisoformat(str(value or "")[:10])
    except ValueError:
        return None


def adherence(con, owner_id, now, day_start=schedule.DEFAULT_DAY_START, days=WINDOW_DAYS):
    """Each scheduled dose of the last `days` days, counted as taken, skipped or not marked.

    Doses still to come today (upcoming, or due within the grace period) are left out: a
    dose at 20:00 has not been missed at noon.
    """
    today = now.date()
    since = today - datetime.timedelta(days=days - 1)
    meds = db.list_medications(con, active_only=True, owner_id=owner_id)
    logged = doselog.dose_log(con, owner_id, since=since.isoformat())
    per_med, unmarked = {}, []
    for offset in range(days):
        day = since + datetime.timedelta(days=offset)
        for row in doses.board(schedule.plan(meds, today=day, day_start=day_start), logged, now):
            if row["status"] not in ("taken", "skipped", "missed"):
                continue
            counts = per_med.setdefault(row["med"]["name"], {"taken": 0, "skipped": 0, "missed": 0})
            counts[row["status"]] += 1
            if row["status"] == "missed":
                unmarked.append({"day": day, "at": row["at"], "med": row["med"]["name"]})
    total = {k: sum(c[k] for c in per_med.values()) for k in ("taken", "skipped", "missed")}
    return {"since": since, "until": today, "per_med": per_med, "unmarked": unmarked, **total,
            "scheduled": sum(total.values())}


def supplies(con, owner_id, today):
    """Medicines that are out, running low within a week, or expiring within a month."""
    out = []
    for med in db.list_medications(con, active_only=True, owner_id=owner_id):
        stock, expiry = doses.stock_state(med, today), doses.expiry_state(med, today)
        if stock["level"] in ("out", "low"):
            left = doses.count_text(stock["left"], stock["unit"])
            when = f", runs out around {stock['runs_out']:%-d %B}" if stock.get("runs_out") else ""
            out.append({"tone": "bad" if stock["level"] == "out" else "warn", "med": med["name"],
                        "text": f"{med['name']}: {left} left{when}"})
        if expiry:
            out.append({"tone": "bad" if expiry == "expired" else "warn", "med": med["name"],
                        "text": f"{med['name']}: {'expired' if expiry == 'expired' else 'expires'} "
                                f"{_day(med.get('expires')):%-d %B %Y}"})
    return out


def flagged_results(con, owner_id, since):
    """Lab results marked high, low or abnormal, taken since `since` - as printed, not judged."""
    by_record = db.lab_results_by_record(con, [owner_id])
    records = {r["id"]: r for r in db.list_records(con, owner_id=owner_id, limit=1000)}
    out = []
    for record_id, results in by_record.items():
        record = records.get(record_id) or {}
        for r in results:
            when = _day(r.get("taken_on")) or _day(record.get("service_date"))
            if when and when >= since and FLAGGED.match(str(r.get("flag") or "")):
                out.append({"name": r["name"], "value": r["value"], "unit": r.get("unit") or "",
                            "range": r.get("reference_range") or "", "flag": r["flag"], "day": when})
    return sorted(out, key=lambda r: r["day"], reverse=True)


def recent_records(con, owner_id, since):
    """What was filed with a date in the window, newest first."""
    rows = db.list_records(con, owner_id=owner_id, limit=1000)
    return [r for r in rows if (_day(r.get("service_date")) or datetime.date.min) >= since]


def report(con, owner_id, now=None):
    """The whole week, as data. `now` is the viewer's wall clock (session.local_now)."""
    now = now or datetime.datetime.now()
    profile = db.get_profile(con, owner_id)
    day_start = schedule.valid_day_start(profile.get("day_start"))
    taken = adherence(con, owner_id, now, day_start)
    return {
        "patient": (profile.get("full_name") or "").strip(),
        "guardian": liaison.emergency_contact(profile),
        "now": now,
        "doses": taken,
        "supplies": supplies(con, owner_id, now.date()),
        "outstanding": liaison.update(con, owner_id, now.date()),
        "results": flagged_results(con, owner_id, taken["since"]),
        "records": recent_records(con, owner_id, taken["since"]),
    }


def headline(rep):
    """One sentence for the top of the report: the doses, said plainly."""
    d = rep["doses"]
    if not d["scheduled"]:
        return "No scheduled doses this week."
    line = f"{d['taken']} of {d['scheduled']} scheduled doses marked taken this week"
    extra = [f"{d['missed']} not marked"] if d["missed"] else []
    extra += [f"{d['skipped']} skipped"] if d["skipped"] else []
    return line + (f" ({', '.join(extra)})." if extra else ".")


def message(rep):
    """The report as words the patient sends to their family member themselves."""
    who, g = rep["patient"] or "me", rep["guardian"]
    d, now = rep["doses"], rep["now"]
    lines = [f"Weekly update for {who} · {d['since']:%-d %b} to {d['until']:%-d %b %Y}", ""]
    if g:
        lines += [f"Hi {g['name'].split()[0]}, this is what my medical vault says about this week. "
                  "It comes from what I have marked and filed, not from a doctor.", ""]
    lines += ["MEDICINES", headline(rep)]
    for name, c in sorted(rep["doses"]["per_med"].items()):
        lines.append(f"  · {name}: {c['taken']} taken, {c['missed']} not marked, {c['skipped']} skipped")
    for u in d["unmarked"]:
        lines.append(f"  Not marked: {u['med']} at {u['at']} on {u['day']:%a %-d %b}")
    lines += ["", "SUPPLIES"] + ([f"  · {s['text']}" for s in rep["supplies"]] or ["  Nothing running low."])
    lines += ["", "TO FOLLOW UP"] + ([f"  · {i['title']}" for i in rep["outstanding"]] or ["  Nothing outstanding."])
    lines += ["", "RESULTS FLAGGED ON THE REPORT"]
    lines += [f"  · {r['name']} {r['value']} {r['unit']} ({r['flag']}; range {r['range'] or 'not printed'}), "
              f"{r['day']:%-d %b}" for r in rep["results"]] or ["  None this week."]
    lines += ["", "FILED THIS WEEK"]
    lines += [f"  · {r.get('service_date') or ''} {r['title']}" + (f" ({r['provider']})" if r.get("provider") else "")
              for r in rep["records"]] or ["  Nothing new."]
    lines += ["", f"Sent from my Tallyguard vault on {now:%-d %B %Y at %H:%M}. "
              "In an emergency, call 911 first."]
    return "\n".join(lines) + "\n"
