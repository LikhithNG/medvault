#!/usr/bin/env python3
"""Which agent is which, and which Madison role each one plays.

The Assignment 2 architecture named three agents — Reader, Checker, Advocate — and mapped
them onto Madison's Intelligence, Research and Performance roles. That mapping lived on a
Figma board and nowhere in the code, so the word "Madison" appeared exactly zero times in
this project while three of its agents sat in it working.

This is the mapping, in the repo, as data. It is not a comment: tests/test_agents.py
resolves every module and entry point listed here, so renaming dispute.letter without
updating this file fails the suite rather than quietly making the architecture diagram
wrong.

Two more followed. The Scheduler takes Madison's **Content** role - the fifth and last
unused - because it composes something out of the records: a day's plan and a calendar.
The Liaison takes **Performance**, which it shares with the Advocate, and the sharing is
honest rather than forced: both carry findings out to a third party - one to a billing
office, one to a care team. Inventing a sixth role to keep every row unique would have
been tidier and less true.

A fourth agent exists that Assignment 2 did not plan for. MedVault grew a records vault
and a bot that answers questions about it, which is Madison's **Experience** role — the
one role of the five that the original design never used. It is listed here as what it is
rather than left off because it was not in the plan.

DOES NOT DO is a column on purpose. It was a column on the Assignment 2 board too, and it
is the half of an agent's description that stops it being asked to do the thing it must
not. The Checker never asks a model what a charge should cost; the Advocate never writes
a sentence a model produced; the Reader never decides what anything is worth.
"""

AGENTS = (
    {
        "name": "Reader",
        "madison": "Intelligence",
        "module": "extract",
        "entry": "read_document",
        "also": ("read_bill", "read_bill_verified"),
        "does": "Turn an uploaded photograph or PDF into structured line items and records.",
        "does_not": ("decide what anything should cost", "assign a verdict",
                     "produce any figure that reaches a patient"),
        "input": "an image or a text layer",
        "output": "line_items[] · kind, date, provider, title, summary, medications[]",
        "generative": True,
        "budget_s": 90,
        # Measured reads took 6.4 and 9.6 s. At 45 s, two hung models spent the whole budget
        # before a working one was asked; at 30 s a third model still has 30 s to read.
        "request_s": 30,
        "egress": ("Google Gemini: the page image, or its text layer",
                   "Groq: a bill's text layer, when a Groq key is set"),
        "traced": True,
    },
    {
        "name": "Checker",
        "madison": "Research",
        "module": "checker",
        "entry": "check_bill",
        "also": ("check_line", "load_reference"),
        "does": "Compare each line against that hospital's own published price, on a "
                "stated basis, and assign a verdict with a receipt.",
        "does_not": ("call a model, ever", "estimate a price that is not published",
                     "report NOT_POSTED as an overcharge"),
        "input": "line_items[] + the reference table",
        "output": "verdict · amount_over · basis · source_url · collected_date",
        "generative": False,
        "budget_s": 20,
        "egress": ("CMS fee schedule API: CPT codes only, nothing about the patient",),
        "traced": True,
    },
    {
        "name": "Advocate",
        "madison": "Performance",
        "module": "dispute",
        "entry": "letter",
        "also": (),
        "does": "Rank the findings by dollars at stake and build the letter, quoting the "
                "hospital's own figure and file for every line.",
        "does_not": ("write a sentence a model produced",
                     "quote a line without a complete receipt",
                     "claim money is owed back"),
        "input": "a reviewed bill + rights findings + record gaps",
        "output": "a sendable letter, ranked, every figure sourced",
        "generative": False,
        "budget_s": 2,
        "egress": (),
        "traced": True,
    },
    {
        "name": "Companion",
        "madison": "Experience",
        "module": "ask",
        "entry": "answer",
        "also": ("brief", "triage", "context_pack"),
        "does": "Answer a patient's questions about their own records, and run the checks "
                "that need no model before any question is asked.",
        "does_not": ("advise on a dose", "judge whether something is safe",
                     "check drug interactions", "answer an emergency"),
        "input": "a question + that patient's own records",
        "output": "kind · answer · the records it cites",
        "generative": True,
        "budget_s": 30,
        "request_s": 12,
        # The models asked first, by measurement (tools/companion_eval.py): in three runs
        # the light model answered all ten cases correctly in about a second, while the
        # pool's default first model took 5.8 s at the median and once 23 s. The rest of
        # the pool stays behind them. The Reader keeps the default order - reading a
        # photograph is where the stronger model is worth the wait.
        "prefer": ("gemini-flash-lite-latest", "gemini-3.5-flash-lite"),
        "egress": ("Google Gemini: the question and the text of the patient's records",),
        "traced": True,
    },
)

AGENTS = AGENTS + (
    {
        "name": "Scheduler",
        "madison": "Content",
        "module": "schedule",
        "entry": "plan",
        "also": ("parse", "times_for", "calendar", "next_due", "course_end"),
        "does": "Turn a prescription's frequency into today's doses and a calendar file "
                "that rings from the patient's own phone.",
        "does_not": ("schedule an as-needed medicine", "invent clinical timing",
                     "guess a frequency it cannot read",
                     "keep ringing after a course ends"),
        "input": "the patient's active medicines + the time their day starts",
        "output": "doses[] · as_needed[] · unreadable[] · a .ics calendar",
        "generative": False,
        "budget_s": 1,
        "egress": (),
        "traced": False,
    },
    {
        "name": "Liaison",
        "madison": "Performance",
        "module": "liaison",
        "entry": "update",
        "also": ("follow_ups", "message"),
        "does": "Collect what a patient's own records say is outstanding - an overdue "
                "follow-up, an allergy collision, an untimeable dose - for the care team "
                "the patient chose.",
        "does_not": ("decide anybody needs care", "read a symptom or score a risk",
                     "report to a clinician the patient did not choose",
                     "send anything on the patient's behalf"),
        "input": "one patient's records + their care team",
        "output": "items[] each naming its source record · a message the patient sends",
        "generative": False,
        "budget_s": 1,
        "egress": (),
        "traced": False,
    },
    {
        "name": "Guardian",
        "madison": "Performance",
        "module": "guardian",
        "entry": "report",
        "also": ("headline", "message"),
        "does": "Write the week a patient's own dose log and records describe - doses marked, "
                "supplies running low, follow-ups outstanding, results flagged, papers filed - "
                "for the family member on their emergency card.",
        "does_not": ("judge anybody's health", "call an unmarked dose a missed one",
                     "send anything on the patient's behalf"),
        "input": "one patient's dose log, medicines, records + their emergency contact",
        "output": "a weekly report · a message the patient sends their family",
        "generative": False,
        "budget_s": 1,
        "egress": (),
        "traced": False,
    },
    {
        "name": "Historian",
        "madison": "Research",
        "module": "history",
        "entry": "evidence_pack",
        "also": ("timeline", "search"),
        "does": "Search every one of a patient's records - visit notes, prescriptions, "
                "reports - and lay out each medicine's history: when it first appears, how "
                "it began, every strength it was written at and where it stands now, each "
                "fact with the record it came from, so the Companion answers from all of "
                "them and not the newest few.",
        "does_not": ("call a model", "give a start date the records do not",
                     "say whether a medicine or a dose was right"),
        "input": "one patient's records, their text, medicines and results + a question",
        "output": "a cited medication history · the records that match the question",
        "generative": False,
        "budget_s": 2,
        "egress": (),
        "traced": False,
    },
)

# What each field above is for, now that the registry is read at run time and not only
# by the diagnostics screen:
#
#   budget_s  the most time the agent may take, end to end. Model calls are given what is
#             left of it (gemini.generate's deadline), so a slow provider produces an honest
#             failure inside the budget instead of a spinner for minutes.
#   request_s for an agent that calls a model, the longest any single request may take
#             before the pool moves on to the next model. Measured: the Companion's first
#             model hung for most of 27 seconds while the next one answered in under one,
#             so a whole-call budget alone still left a patient waiting.
#   egress    every third party the agent sends data to, and what. Empty means nothing
#             leaves the server. This is the list the privacy copy has to agree with.
#   traced    whether runtime.span records the run. The agents a person starts (reading,
#             pricing, writing, answering) are; the two that recompute on every redraw are
#             not, or every click would write a row.

BY_NAME = {a["name"]: a for a in AGENTS}
MADISON_ROLES = tuple(a["madison"] for a in AGENTS)


def resolve(agent):
    """The actual callable this agent's entry point names. Raises if it has moved."""
    module = __import__(agent["module"])
    return getattr(module, agent["entry"])


def roster():
    """One line per agent, for the diagnostics screen."""
    return [f"{a['name']:<10} {a['madison']:<13} {a['module']}.{a['entry']}"
            f"{'  (model)' if a['generative'] else '  (deterministic)'}"
            for a in AGENTS]
