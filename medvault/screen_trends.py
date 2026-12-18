#!/usr/bin/env python3
"""Results over time, on the Records screen: each test's values from every record."""
import altair as alt
import pandas as pd
import streamlit as st

import trends
import ui
import ui_kit as kit
from session import visible_owners

MAX_TESTS = 30          # the most-measured first; a vault with more is scrolled, not drawn
# The Deep Iris tokens (theme_iris.py): the accent passes contrast on the card as a mark,
# and the axes wear the muted text token and the hairline, so the line is what is read.
ACCENT, MUTED, HAIRLINE, CARD = "#403CD5", "#5E5E86", "#ECECF3", "#FFFFFF"


def _chart(group):
    """One test's values as a line with a marker per result. Not pinned to zero: a line is
    read by its slope, and an A1c of 5.9 then 6.1 drawn from zero is a flat line."""
    unit = group["latest"].get("unit") or ""
    frame = pd.DataFrame({"Date": pd.to_datetime([p["date"] for p in group["points"]]),
                          "Result": [trends.number(p["value"]) for p in group["points"]]})
    base = alt.Chart(frame).encode(
        x=alt.X("Date:T", title=None, axis=alt.Axis(format="%b %Y", tickCount=4, grid=False,
                                                    labelColor=MUTED, domainColor=HAIRLINE, tickColor=HAIRLINE)),
        y=alt.Y("Result:Q", title=unit or None, scale=alt.Scale(zero=False, nice=True),
                axis=alt.Axis(tickCount=4, labelColor=MUTED, titleColor=MUTED, gridColor=HAIRLINE,
                              domain=False, ticks=False)),
        tooltip=[alt.Tooltip("Date:T", format="%-d %b %Y"),
                 alt.Tooltip("Result:Q", title=f"Result{f' ({unit})' if unit else ''}")])
    line = base.mark_line(color=ACCENT, strokeWidth=2)
    points = base.mark_point(color=ACCENT, filled=True, size=80, opacity=1, stroke=CARD, strokeWidth=2)
    return (line + points).properties(height=180).configure_view(strokeWidth=0)


def _table(points):
    return [{"Date": p["date"] or "no date", "Result": f"{p['value']} {p.get('unit') or ''}".strip(),
             "Range": p.get("reference_range") or "", "Flag": p.get("flag") or "",
             "From": p["record_title"] + (f" (and {p['sources'] - 1} more)" if p["sources"] > 1 else "")}
            for p in points]


# The lab's own flag letters, spelled out on a tile. Anything else is shown as printed.
FLAG_WORDS = {"H": "High", "HH": "High", "L": "Low", "LL": "Low", "A": "Abnormal"}


def tracked(con):
    """Every test measured more than once, the ones the lab flagged last time first."""
    groups = [g for g in trends.history(con, visible_owners()) if len(g["points"]) >= 2]
    return sorted(groups, key=lambda g: not g["latest"].get("flag"))


def _tile(group):
    """One test at a glance: the latest value, the lab's flag on it, and a small line."""
    esc, latest, points = ui.esc, group["latest"], group["points"]
    flag = (latest.get("flag") or "").strip()
    nums = [trends.number(p["value"]) for p in points] if group["chartable"] else []
    change = ""
    if len(nums) >= 2 and None not in nums[-2:]:
        step = nums[-1] - nums[-2]
        arrow = "↑" if step > 0 else "↓" if step < 0 else "→"
        change = f" · <b>{arrow} {abs(step):g}</b> since the last one"
    since = next((p["date"][:7] for p in points if p.get("date")), "")
    try:
        since = f" since {pd.Timestamp(since):%b %Y}" if since else ""
    except ValueError:
        since = ""
    badge = kit.chip(esc(FLAG_WORDS.get(flag.upper(), flag)), "warn") if flag else ""
    unit = f"<small>{esc(latest['unit'])}</small>" if latest.get("unit") else ""
    return (f"<div class='mv-tile'><div class='t'>{esc(group['name'])}{badge}</div>"
            f"<div class='row'><div class='v'>{esc(latest['value'])}{unit}</div>"
            f"{kit.sparkline(nums, 'warn' if flag else '')}</div>"
            f"<div class='s'>{len(points)} results{since}{change}</div></div>")


def results_over_time(con, groups=None):
    """Every test measured more than once, oldest value first, with a chart when the values
    are numbers in one unit. Nothing here judges a value: the flags are the lab's own."""
    groups = tracked(con) if groups is None else groups
    if not groups:
        return
    st.markdown(ui.section(f"Results over time · {len(groups)} test{'' if len(groups) == 1 else 's'}"),
                unsafe_allow_html=True)
    st.caption("Each test's values from every record, oldest first. The flags are the lab's "
               "own: MedVault does not judge whether a result is normal.")
    shown = groups[:MAX_TESTS]
    st.markdown(f"<div class='mv-tiles'>{''.join(_tile(g) for g in shown)}</div>",
                unsafe_allow_html=True)
    st.caption("Open a test for its chart and every value.")
    for group in shown:
        latest = group["latest"]
        unit = f" {latest['unit']}" if latest.get("unit") else ""
        with st.expander(f"{group['name']} · {len(group['points'])} results · latest {latest['value']}{unit}"):
            if group["chartable"]:
                st.altair_chart(_chart(group), use_container_width=True)
            st.dataframe(_table(group["points"]), hide_index=True, use_container_width=True)
