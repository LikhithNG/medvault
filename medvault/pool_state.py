#!/usr/bin/env python3
"""Which models in a pool are out of daily quota, and for how long.

Both clients retire a model that answers RESOURCE_EXHAUSTED and move to the next one.
That was written for a batch run: a process that lives for minutes, inside which a daily
cap never resets, so retirement could be permanent and nothing was lost.

The Streamlit server is not that process. It lives for days. A cap that resets at midnight
never un-retired anything, so one busy afternoon left the pool permanently empty and every
later visitor was told the reading service did not respond - which was true, and which no
amount of waiting or retrying fixed, because the state was in memory rather than at Google.

Retirement is therefore timed. A model comes back after RETIRE_SECONDS and is tried again;
if the cap really is still in force it answers RESOURCE_EXHAUSTED and is retired afresh,
which costs one request an hour and keeps the app alive.
"""
import os, time

# An hour. The cap resets daily, so an expiry this short usually re-retires the model
# immediately - that is the intended trade: one wasted request against a dead deployment.
RETIRE_SECONDS = int(os.environ.get("POOL_RETIRE_SECONDS", "3600"))


def new_state():
    """A fresh retirement record. Each client keeps its own - their quotas are separate."""
    return {}


def retire(state, model, now=None):
    """Record that `model` is out of quota. Returns a new state; `state` is not touched."""
    return {**state, model: (now if now is not None else time.time())}


def is_retired(state, model, now=None):
    at = state.get(model)
    if at is None:
        return False
    now = now if now is not None else time.time()
    return (now - at) < RETIRE_SECONDS


def retired(state, pool, now=None):
    """The models in `pool` still serving out a retirement, in pool order."""
    return [m for m in pool if is_retired(state, m, now)]


def available(state, pool, now=None):
    return [m for m in pool if not is_retired(state, m, now)]


# Ten minutes. A model that hangs to its request cap usually hangs for the next caller too:
# on 18 December 2026 the pool's first two models did, and every photo waited out both caps
# before reaching the light model that answered. A hung model is asked last for this long -
# moved to the back of the pool, never dropped, so a pool of hung models still answers.
COOL_SECONDS = int(os.environ.get("POOL_COOL_SECONDS", "600"))


def cool(state, model, now=None):
    """Record that `model` hung. Returns a new state; `state` is not touched."""
    return retire(state, model, now)


def is_cooling(state, model, now=None):
    at = state.get(model)
    if at is None:
        return False
    now = now if now is not None else time.time()
    return (now - at) < COOL_SECONDS


def warm_first(order, state, now=None):
    """`order` with the models that hung recently moved to the back, each group in order."""
    cooling = [m for m in order if is_cooling(state, m, now)]
    return [m for m in order if m not in cooling] + cooling


def after_failure(result):
    """What a pool does after one model fails, for both clients alike.

    'retire': out of its daily quota - skip it until the quota comes back, try the next.
    'stop':   the request itself is malformed (another model rejects it too), or the
              caller's budget is spent.
    'next':   anything another model may not share - overloaded, unreachable, timed out,
              not available to this key, a per-minute limit, an unreadable answer.

    The clients used to stop on most of the 'next' cases, so one hung or retired model
    ended the call with five others available; and Gemini retired a model for an hour on
    any error containing "429", a per-minute limit or a 400 that mentioned 14290 tokens.
    """
    if result.get("quota") == "daily":
        return "retire"
    if result.get("timed_out") or str(result.get("error", "")).startswith("HTTP 400"):
        return "stop"
    return "next"


def is_timeout(error):
    """A request that ran out its own time cap - worth a different model, not the same one."""
    return isinstance(error, TimeoutError) or "timed out" in str(error).lower()
