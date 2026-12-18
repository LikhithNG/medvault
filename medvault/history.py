#!/usr/bin/env python3
"""The Historian - Madison **Research**: every record searched, and each medicine's
history laid out with the record each fact came from.

The eighth agent. The Companion used to be handed the text of a patient's newest eight
documents and a list of the medicines on their latest prescriptions. Asked "how long has
he been taking metformin?" about the demo patient, it answered with the date of his latest
prescription, 20 November 2026. His first visit a year earlier says "continue metformin",
but that visit was ninth from the top, so its words were never in front of the model.

**It reads everything, without a model.** Every record's title, summary and transcribed
text is searched (BM25, with plain words widened to clinical ones by lay_terms and drug
families by ask.FAMILIES). Every mention of a medicine is read for what its sentence did
to it: started, continued, increased, decreased or stopped. Nothing leaves the server and
nothing here is generated.

**It says what the records say, not what they imply.** The first date in a medicine's
history is the first time it appears in these records. When that first mention says
"continue", the history says it was already being taken by then. It does not invent a
start date the records do not give.

**Every fact carries its record.** Each event names the record it was read from, so the
Companion can cite it and the patient can open it.
"""
import datetime
import math
import re
from collections import Counter

import ask
import db
import lay_terms

SEARCH_LIMIT = 500         # records searched: every one a patient is likely to have
MATCHED_DOCS = 5           # documents whose full text goes to the Companion
NEWEST_WITH_TEXT = 3       # and the newest few, whatever the question
CHARS_PER_MATCH = 1500
QUOTE_CHARS = 170
EVENTS_PER_MEDICINE = 8
NEAREST_ACTION_CHARS = 80  # an action word further than this from a name is not about it

# Generic names read only to notice a medicine a note names that was never on a
# prescription the patient filed - "switched from simvastatin" - which is exactly the
# "what was he on before?" history this agent exists for. It is not a formulary and it
# decides nothing: a name missing from it is simply not noticed in free text.
COMMON_MEDICINES = (
    "metformin", "insulin", "glipizide", "glimepiride", "glyburide", "sitagliptin",
    "empagliflozin", "dapagliflozin", "liraglutide", "semaglutide", "pioglitazone",
    "lisinopril", "enalapril", "ramipril", "benazepril", "losartan", "valsartan",
    "irbesartan", "amlodipine", "nifedipine", "diltiazem", "verapamil", "metoprolol",
    "atenolol", "carvedilol", "propranolol", "bisoprolol", "labetalol", "hydralazine",
    "hydrochlorothiazide", "chlorthalidone", "furosemide", "torsemide", "spironolactone",
    "atorvastatin", "simvastatin", "rosuvastatin", "pravastatin", "lovastatin", "ezetimibe",
    "warfarin", "apixaban", "rivaroxaban", "dabigatran", "edoxaban", "heparin", "enoxaparin",
    "clopidogrel", "ticagrelor", "aspirin", "levothyroxine", "omeprazole", "pantoprazole",
    "esomeprazole", "lansoprazole", "famotidine", "ondansetron", "albuterol", "salbutamol",
    "fluticasone", "budesonide", "montelukast", "tiotropium", "prednisone", "prednisolone",
    "methylprednisolone", "dexamethasone", "amoxicillin", "azithromycin", "doxycycline",
    "cephalexin", "ciprofloxacin", "levofloxacin", "nitrofurantoin", "clindamycin",
    "metronidazole", "acetaminophen", "paracetamol", "ibuprofen", "naproxen", "celecoxib",
    "tramadol", "oxycodone", "hydrocodone", "codeine", "morphine", "gabapentin",
    "pregabalin", "sertraline", "escitalopram", "citalopram", "fluoxetine", "paroxetine",
    "bupropion", "trazodone", "mirtazapine", "duloxetine", "venlafaxine", "alprazolam",
    "lorazepam", "clonazepam", "zolpidem", "allopurinol", "colchicine", "tamsulosin",
    "finasteride", "donepezil", "digoxin", "amiodarone", "nitroglycerin", "isosorbide",
    "methotrexate", "hydroxychloroquine", "levetiracetam", "lamotrigine", "topiramate",
)

# What a sentence did to the medicine it names. Order matters only for display; the
# nearest action word to a name wins.
ACTIONS = (
    ("stopped", r"stop(?:s|ped|ping)?|discontinu\w*|ceas\w*|"
                r"no longer|came off|taken off|switched (?:off|from)"),
    ("started", r"start(?:s|ed|ing)?|began|begin(?:s|ning)?|initiat\w*|commenc\w*|"
                r"newly on|put on|switched to"),
    ("increased", r"increas\w*|rais(?:e|ed|es|ing)|doubl\w*|went up|"
                  r"up(?:ped)? to(?=\s*\d+(?:\.\d+)?\s*(?:mg|mcg|µg|g|ml|units?|iu)\b)"),
    ("decreased", r"decreas\w*|reduc\w*|lowered|lowering|lower(?=\s+(?:dose|strength|to\s*\d))|"
                  r"halv\w*|cut (?:back|down)|taper\w*"),
    ("continued", r"continu\w*|remains? on|still on|stays? on|keep\w* on|same dose"),
)
_ACTION = re.compile("|".join(rf"(?P<{name}>\b(?:{words})\b)" for name, words in ACTIONS),
                     re.I)
# "to lower stroke risk" is a purpose, not a lowered dose. Tested on the few characters
# before the action word only - on the whole clause it was quadratic in OCR text with no
# full stops.
_PURPOSE = re.compile(r"(?:^|\W)to\s+$", re.I)
# "do not stop metformin" keeps metformin going.
_NEGATED = re.compile(r"(?:^|\W)(?:not|never|no|don't|dont|do not|without)\s+(?:\w+\s+)?$", re.I)
# A clause about an allergy names a medicine the patient must NOT take; it is not history.
_ALLERGY = re.compile(r"\ballerg|\bintoleran|\breaction to\b", re.I)
LOOK_BACK = 24              # characters before a word that can change what it means
# "ordered after lisinopril increase" mentions an earlier change; it is not a new one.
_REFERENCE = re.compile(r"\b(?:after|since|following|before|prior to)\b(?:\s+\w+){0,2}\s*$",
                        re.I)
CHANGES = {"increased", "decreased"}
# A clause ends at a full stop (not a decimal point), a semicolon or a line break.
_CLAUSE = re.compile(r"(?<!\d)\.(?!\d)|[;\n!?]")
_WORD = re.compile(r"[A-Za-z][A-Za-z-]*")
_STRENGTH = re.compile(r"(\d+(?:\.\d+)?)\s*(mg|mcg|µg|g|ml|units?|iu)\b", re.I)

RANK = {"mentioned": 0, "prescribed": 1, "continued": 2, "increased": 3, "decreased": 3,
        "started": 4, "stopped": 4}
# The actions that say who prescribed it - not "continued", which any later visit says.
PRESCRIBING = {"started", "prescribed", "increased", "decreased"}
STATUS_ORDER = {"taking": 0, "ended": 1, "stopped": 2, "mentioned": 3}
STATUS_TEXT = {"taking": "taking now", "ended": "course ended", "stopped": "stopped",
               "mentioned": "named in the records, not on the medicines list"}


# ---- reading what a sentence did to a medicine --------------------------------

def _strength(text):
    """ "1 tablet (20 mg)" -> "20 mg". None when no strength is written."""
    m = _STRENGTH.search(text or "")
    return f"{m.group(1)} {m.group(2).lower()}" if m else None


def _vocabulary(meds):
    """{normalised word: medicine key}. The patient's own medicines first, so a word of
    theirs always means their medicine; then common names; then the parts of a hyphenated
    name of theirs ("clavulanate") that nothing else claimed."""
    vocab = {}
    for m in meds:
        for word in ask._names(m):
            vocab.setdefault(word, ask._drug_key(m.get("name")))
    for name in COMMON_MEDICINES + tuple(n for members in ask.FAMILIES.values()
                                         for n in members):
        vocab.setdefault(ask._norm(name), ask._norm(name))
    for m in meds:
        for part in re.split(r"[-/\s]+", (m.get("name") or "").lower()):
            word = ask._norm(part)
            if len(word) >= 5 and word not in ask.GENERIC_WORDS:
                vocab.setdefault(word, ask._drug_key(m.get("name")))
    return vocab


def _quote(clause, start, end):
    """The clause a medicine was named in, trimmed around the name if it is long."""
    text = " ".join(clause.split())
    if len(text) <= QUOTE_CHARS:
        return text
    name = " ".join(clause[start:end].split())
    at = max(text.find(name), 0)
    lo = max(0, at - QUOTE_CHARS // 3)
    return ("…" if lo else "") + text[lo:lo + QUOTE_CHARS].strip() + "…"


def _nearest_action(clause, actions, start, end):
    """The action word closest to a name in its clause, or "mentioned"."""
    best, best_gap = "mentioned", NEAREST_ACTION_CHARS + 1
    for a_start, a_end, name in actions:
        gap = start - a_end if a_end <= start else a_start - end
        if 0 <= gap < best_gap:
            best, best_gap = name, gap
    return best


def mentions(text, vocab):
    """Every medicine a text names, with what its clause did to it, the strength written
    after it and the clause itself. One per medicine per clause."""
    out = []
    for clause in _CLAUSE.split(text or ""):
        if _ALLERGY.search(clause):
            continue
        hits = [(w.start(), w.end(), vocab[ask._norm(w.group(0))], w.group(0))
                for w in _WORD.finditer(clause) if ask._norm(w.group(0)) in vocab]
        if not hits:
            continue
        actions = []
        for a in _ACTION.finditer(clause):
            before = clause[max(0, a.start() - LOOK_BACK):a.start()]
            if not (_PURPOSE.search(before) or _NEGATED.search(before)):
                actions.append((a.start(), a.end(), a.lastgroup))
        seen = set()
        for i, (start, end, key, word) in enumerate(hits):
            if key in seen:
                continue
            seen.add(key)
            action = ("mentioned" if _REFERENCE.search(clause[max(0, start - 40):start])
                      else _nearest_action(clause, actions, start, end))
            # its strength is written after it, before the next medicine - and for a change
            # the last one written is the new one: "from 500 mg to 1000 mg"
            stop = next((h[0] for h in hits[i + 1:] if h[2] != key), len(clause))
            written = [f"{m.group(1)} {m.group(2).lower()}"
                       for m in _STRENGTH.finditer(clause, end, stop)]
            strength = (written[-1] if action in CHANGES else written[0]) if written else None
            out.append({"key": key, "word": word, "action": action, "dose": strength,
                        "quote": _quote(clause, start, end)})
    return out


# ---- one patient's records, read once -----------------------------------------

def _load(con, owner_id):
    # list_records and list_medications read owner_id=None as "every owner"
    if owner_id is None:
        raise ValueError("the Historian reads one patient's records; owner_id is required")
    records = db.list_records(con, owner_id=owner_id, limit=SEARCH_LIMIT)
    return {
        "records": records,
        "texts": db.record_texts(con, owner_id),
        "meds": db.list_medications(con, active_only=False, owner_id=owner_id),
        "results": db.lab_results_by_record(con, [owner_id]),
    }


def _date(r):
    """The date printed on the document. Never the day it was uploaded: an old
    prescription filed today must not read as "first named" today."""
    return str(r["service_date"])[:10] if r.get("service_date") else ""


def _merge(found, key, event):
    """Keep one event per medicine per record: the strongest action, the first strength
    written, and the words that gave the action."""
    prev = found.get(key)
    if prev is None:
        found[key] = event
        return
    stronger = RANK[event["action"]] > RANK[prev["action"]]
    # "stop" and "continue" for one medicine in one record is not a stop: showing a
    # medicine someone takes as stopped is the worse mistake of the two
    if {event["action"], prev["action"]} == {"stopped", "continued"}:
        stronger = event["action"] == "continued"
    found[key] = {**prev,
                  "action": event["action"] if stronger else prev["action"],
                  "quote": event["quote"] if stronger and event["quote"] else prev["quote"],
                  "dose": prev["dose"] or event["dose"],
                  "frequency": prev.get("frequency") or event.get("frequency"),
                  "word": prev.get("word") or event.get("word")}


def _events(data):
    """{medicine key: [events]}, every record read - its document, then its summary, then
    the medicines filed off it."""
    vocab = _vocabulary(data["meds"])
    by_record = {}
    for m in data["meds"]:
        by_record.setdefault(m.get("record_id"), []).append(m)
    events = {}
    for r in data["records"]:
        base = {"date": _date(r), "record_id": r["id"], "title": r.get("title"),
                "provider": r.get("provider")}
        found = {}
        for source, text in (("document", data["texts"].get(r["id"])),
                             ("summary", r.get("summary"))):
            for m in mentions(text, vocab):
                _merge(found, m["key"], {**base, "action": m["action"], "dose": m["dose"],
                                         "quote": m["quote"], "word": m["word"],
                                         "source": source, "frequency": None})
        for med in by_record.get(r["id"], []):
            _merge(found, ask._drug_key(med.get("name")),
                   {**base, "action": "prescribed", "dose": _strength(med.get("dose")),
                    "frequency": med.get("frequency"), "quote": "", "word": med.get("name"),
                    "source": "medicines"})
        for key, event in found.items():
            events.setdefault(key, []).append(event)
    for key in events:
        events[key].sort(key=lambda e: (e["date"] or "9999", e["record_id"]))
    return events


# ---- a medicine's history -----------------------------------------------------

def _doses(events):
    out = []
    for e in events:
        if e["dose"] and (not out or out[-1]["dose"] != e["dose"]):
            out.append({"dose": e["dose"], "date": e["date"], "record_id": e["record_id"]})
    return out


def _status(rows, events, today):
    """taking, ended, stopped - from the medicines list, unless a later document says it
    was stopped - or mentioned, for a medicine only ever named in a note."""
    acts = [e for e in events if e["action"] not in ("mentioned",)]
    last_act = acts[-1] if acts else None
    if not rows:
        return "stopped" if last_act and last_act["action"] == "stopped" else "mentioned", None
    latest = max(rows, key=lambda m: (str(m.get("service_date") or ""), m.get("id") or 0))
    stopped_after = (last_act and last_act["action"] == "stopped"
                     and last_act["date"] >= str(latest.get("service_date") or "")[:10])
    if stopped_after or not any(m.get("active") for m in rows):
        return "stopped", latest
    if ask.course_ended(latest, today):
        return "ended", latest
    return "taking", latest


def _began(first):
    return {"started": "started", "continued": "already",
            "prescribed": "prescribed"}.get(first["action"], "seen")


def _one(key, events, rows, today):
    first, last = events[0], events[-1]
    status, latest = _status(rows, events, today)
    name = (latest or {}).get("name") or (first.get("word") or key).strip().capitalize()
    current = None
    if latest is not None and status == "taking":
        current = {"dose": _strength(latest.get("dose")) or latest.get("dose"),
                   "frequency": latest.get("frequency"), "record_id": latest.get("record_id"),
                   "date": str(latest.get("service_date") or "")[:10]}
    ended_on = None
    if status == "ended":
        import schedule
        end = schedule.course_end(latest)
        ended_on = end.isoformat() if end else None
    providers = []
    for e in events:
        who = (e.get("provider") or "").strip()
        if who and e["action"] in PRESCRIBING and who not in providers:
            providers.append(who)
    return {"key": key, "name": name, "status": status, "began": _began(first),
            "first": first, "last": last, "doses": _doses(events), "events": events,
            "current": current, "ended_on": ended_on, "providers": providers,
            "reason": next((m.get("reason") for m in rows if m.get("reason")), None)}


def _timeline(data, today=None):
    today = today or datetime.date.today()
    rows_by_key = {}
    for m in data["meds"]:
        rows_by_key.setdefault(ask._drug_key(m.get("name")), []).append(m)
    line = [_one(key, events, rows_by_key.get(key, []), today)
            for key, events in _events(data).items()]
    return sorted(line, key=lambda m: (STATUS_ORDER[m["status"]], m["first"]["date"] or "9999",
                                       m["name"].lower()))


def timeline(con, owner_id, today=None):
    """Each medicine this patient's records name: when it first appears, how it began,
    every strength it was written at, where it stands now - each fact with its record."""
    return _timeline(_load(con, owner_id), today)


# ---- searching every record ---------------------------------------------------

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by", "can", "could",
    "did", "do", "does", "doing", "ever", "for", "from", "had", "has", "have", "he", "her",
    "hers", "him", "his", "how", "i", "if", "in", "into", "is", "it", "its", "me", "my", "of",
    "on", "or", "our", "she", "so", "than", "that", "the", "their", "them", "then", "there",
    "they", "this", "to", "took", "taken", "take", "takes", "taking", "was", "were", "what",
    "when", "where", "which", "who", "whom", "why", "will", "with", "would", "you", "your",
    "any", "anything", "all", "about", "tell", "show", "patient", "please", "much", "many",
    "long", "get", "got", "on", "currently", "now", "still", "also", "s",
}
# Abbreviations a person types that the records spell out.
SPELLED_OUT = {"er": ("emergency",), "ed": ("emergency",), "a&e": ("emergency",),
               "echo": ("echocardiogram",), "bp": ("blood", "pressure"),
               "afib": ("atrial", "fibrillation"), "ecg": ("ecg", "ekg"),
               "ekg": ("ecg", "ekg")}
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december")
K1, B = 1.5, 0.75
PREFIX_FROM = 4            # a query word this long also finds longer words it starts


def _tokens(text):
    out = []
    for t in re.findall(r"[a-z0-9&]+", (text or "").lower()):
        if len(t) > 4 and t.endswith("s") and not t.endswith("ss"):
            t = t[:-1]
        out.append(t)
    return out


def _document(r, data):
    """Everything a record could be found by: its words, its results, the medicines filed
    off it, its kind, who wrote it, and the month and year it is dated."""
    parts = [r.get("title"), r.get("summary"), r.get("kind"), r.get("provider"),
             data["texts"].get(r["id"])]
    parts += [t.get("name") for t in data["results"].get(r["id"], [])]
    parts += [m.get("name") for m in data["meds"] if m.get("record_id") == r["id"]]
    when = _date(r)
    if len(when) >= 7 and when[5:7].isdigit() and 1 <= int(when[5:7]) <= 12:
        parts += [MONTHS[int(when[5:7]) - 1], when[:4]]
    return Counter(_tokens(" ".join(p for p in parts if p)))


def _query(question, data, exclude=()):
    """The question's words, widened: plain words to clinical ones, a drug family to its
    members, an abbreviation to what the records spell out."""
    words = [t for t in _tokens(question) if t not in STOPWORDS and t not in exclude]
    extra = []
    for term in lay_terms.expand(question)[1:]:
        extra += _tokens(term)
    for family, members in ask.FAMILIES.items():
        if family in words or family + "s" in (question or "").lower():
            for name in members:
                extra += _tokens(name.replace("-", " "))
    for w in words:
        extra += SPELLED_OUT.get(w, ())
    return list(dict.fromkeys(words + [t for t in extra if t not in STOPWORDS]))


def _tf(term, doc):
    if len(term) < PREFIX_FROM:
        return doc.get(term, 0)
    return sum(n for word, n in doc.items() if word.startswith(term))


def _rank(data, question, exclude=()):
    records = data["records"]
    if not records:
        return []
    docs = [_document(r, data) for r in records]
    lengths = [sum(d.values()) or 1 for d in docs]
    average = sum(lengths) / len(lengths)
    scores = [0.0] * len(records)
    for term in _query(question, data, exclude):
        tfs = [_tf(term, d) for d in docs]
        df = sum(1 for n in tfs if n)
        if not df:
            continue
        idf = math.log(1 + (len(records) - df + 0.5) / (df + 0.5))
        for i, n in enumerate(tfs):
            if n:
                scores[i] += idf * n * (K1 + 1) / (n + K1 * (1 - B + B * lengths[i] / average))
    ranked = sorted(((s, i) for i, s in enumerate(scores) if s > 0), key=lambda x: -x[0])
    return [{**records[i], "score": round(s, 3)} for s, i in ranked]


def _name_words(con, owner_id):
    """The patient's own name: on every letterhead, so it says nothing about which record
    a question is about."""
    import accounts
    acct = accounts.get(con, owner_id) or {}
    return set(_tokens(acct.get("display_name") or ""))


def search(con, owner_id, question):
    """This patient's records that match a question, best first, each with its score."""
    return _rank(_load(con, owner_id), question, _name_words(con, owner_id))


# ---- what the Companion is handed ---------------------------------------------

def _event_line(e):
    bits = [e["date"] or "undated", e["action"]]
    if e.get("dose"):
        bits.append(e["dose"] + (f" {e['frequency']}" if e.get("frequency") else ""))
    elif e.get("frequency"):
        bits.append(e["frequency"])
    line = "    " + " · ".join(bits) + f" · record {e['record_id']}"
    return line + (f': "{e["quote"]}"' if e.get("quote") else "")


def _shown_events(events):
    """Every change, the first and the last; mentions only when there is room."""
    keep = [e for i, e in enumerate(events)
            if i in (0, len(events) - 1) or e["action"] != "mentioned"]
    if len(keep) > EVENTS_PER_MEDICINE:
        keep = keep[:1] + keep[-(EVENTS_PER_MEDICINE - 1):]
    return keep


def _began_text(m):
    f = m["first"]
    where = f"{f['date'] or 'undated'} (record {f['record_id']})"
    return {"started": f"started {where}",
            "already": f"in these records since {where}, already being taken then - the "
                       f"records do not say when it was begun",
            "prescribed": f"first prescribed {where}"}.get(m["began"],
                                                           f"first named in these records {where}")


def history_text(line, searched):
    """The worked history, as the Companion reads it."""
    head = (f"MEDICATION HISTORY - read by the Historian out of all {searched} of their "
            "records, without AI, oldest event first. A first date is the first time a "
            "medicine appears in these records, which is not always the day it was begun.")
    if not line:
        return head + "\n- no medicine is named in their records"
    parts = [head]
    for m in line:
        bits = [m["name"], STATUS_TEXT[m["status"]]]
        if m["current"]:
            now = m["current"]
            bits[-1] += (f": {now['dose'] or '?'}"
                         + (f", {now['frequency']}" if now.get("frequency") else "")
                         + f" (latest prescription {now['date'] or 'undated'}, "
                           f"record {now['record_id']})")
        if m["ended_on"]:
            bits[-1] += f" on {m['ended_on']}"
        bits.append(_began_text(m))
        if m["doses"]:
            bits.append("strengths written: " + " → ".join(
                f"{d['dose']} ({d['date'] or 'undated'}, record {d['record_id']})"
                for d in m["doses"]))
        if m["providers"]:
            bits.append("prescribed by " + "; ".join(m["providers"][:3]))
        parts.append("- " + " · ".join(bits))
        parts += [_event_line(e) for e in _shown_events(m["events"])]
    return "\n".join(parts)


def _matched_text(matched, data, searched):
    parts = [f"\nRECORDS THAT MATCH THIS QUESTION - the Historian's search of all {searched} "
             "records, best match first, with their full text"]
    for r in matched:
        parts.append(f"[record {r['id']}] {_date(r) or 'undated'} · {r.get('kind')} · "
                     f"{r.get('title')}" + (f" · {r['provider']}" if r.get("provider") else ""))
        if r.get("summary"):
            parts.append(f"    summary: {r['summary']}")
        text = " ".join((data["texts"].get(r["id"]) or "").split())
        if text:
            parts.append("    document text: " + text[:CHARS_PER_MATCH])
    return "\n".join(parts)


def evidence_pack(con, owner_id, question, today=None):
    """(text, sources, found): the Companion's context with the Historian's work first -
    each medicine's history, then the records that match the question in full - and the
    card, medicines and every record's header after it, as before.

    `found` is what the search did: {"searched": records read, "matched": [record ids],
    "medicines": medicines traced}, for the line under the answer."""
    data = _load(con, owner_id)
    searched = len(data["records"])
    line = _timeline(data, today)
    matched = _rank(data, question, _name_words(con, owner_id))[:MATCHED_DOCS]
    matched_ids = [r["id"] for r in matched]
    newest = [r["id"] for r in data["records"][:NEWEST_WITH_TEXT] if r["id"] not in matched_ids]
    preface = history_text(line, searched) + (_matched_text(matched, data, searched)
                                              if matched else "")
    text, sources = ask.context_pack(con, owner_id, preface=preface, text_for=newest)
    sources = {**sources, **{r["id"]: {k: v for k, v in r.items() if k != "score"}
                             for r in matched}}
    return text, sources, {"searched": searched, "matched": matched_ids,
                           "medicines": len(line)}
