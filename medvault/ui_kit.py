"""The app-style parts for the Medicines, Ask and Records screens.

Loaded after theme_iris.CSS, so these rules sit on top of the Deep Iris tokens. ui.py is
near its size ceiling, so the newer pieces live here: a day summary with a progress ring,
dose rows grouped by time of day, medicine cards with a stock meter, result tiles with a
sparkline, and a record timeline. Every helper takes text that is already escaped; none of
them escapes for the caller, so the screens keep the one place each value is escaped.

Streamlit puts `st-key-<key>` on a keyed container, which is how a card and the buttons
inside it are styled as one piece: the markup and the buttons are siblings in that block.
"""

# Small line icons, 24-unit viewBox, drawn with currentColor.
_ICONS = {
    "pill": "<path d='M10.5 20.5 3.5 13.5a5 5 0 0 1 7-7l7 7a5 5 0 0 1-7 7Z'/><path d='m8.5 8.5 7 7'/>",
    "sun": "<circle cx='12' cy='12' r='4'/><path d='M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4'/>",
    "sunset": "<path d='M12 10V2M5.2 11.2 3.8 9.8M2 18h2M20 18h2M18.8 11.2l1.4-1.4M22 22H2M16 18a4 4 0 0 0-8 0'/>",
    "moon": "<path d='M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z'/>",
    "cloud": "<path d='M17.5 19a4.5 4.5 0 1 0-1.4-8.8A6 6 0 1 0 6 18.9'/><path d='M6 19h11.5'/>",
    "flask": "<path d='M9 3h6M10 3v6L4.5 18.5A1.7 1.7 0 0 0 6 21h12a1.7 1.7 0 0 0 1.5-2.5L14 9V3'/><path d='M7.5 15h9'/>",
    "scan": "<path d='M3 7V5a2 2 0 0 1 2-2h2M17 3h2a2 2 0 0 1 2 2v2M21 17v2a2 2 0 0 1-2 2h-2M7 21H5a2 2 0 0 1-2-2v-2'/><circle cx='12' cy='12' r='3'/>",
    "steth": "<path d='M5 3v6a5 5 0 0 0 10 0V3'/><path d='M10 14v2a5 5 0 0 0 10 0v-2'/><circle cx='20' cy='12' r='2'/>",
    "shield": "<path d='M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z'/>",
    "card": "<rect x='2' y='5' width='20' height='14' rx='2'/><path d='M2 10h20'/>",
    "receipt": "<path d='M4 2v20l3-2 3 2 2-2 2 2 3-2 3 2V2l-3 2-3-2-2 2-2-2-3 2Z'/><path d='M8 9h8M8 13h6'/>",
    "file": "<path d='M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z'/><path d='M14 2v6h6'/>",
    "alert": "<path d='M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z'/><path d='M12 9v4M12 17h.01'/>",
    "clock": "<circle cx='12' cy='12' r='9'/><path d='M12 7v5l3 2'/>",
    "check": "<path d='m5 12 5 5L20 7'/>",
    "chat": "<path d='M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2Z'/>",
    "phone": "<path d='M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2Z'/>",
}

KIND_ICON = {"prescription": "pill", "lab": "flask", "imaging": "scan", "visit": "steth",
             "vaccination": "shield", "insurance": "card", "bill": "receipt", "other": "file"}

# Time of day for a dose at "HH:MM": the label and its icon.
_SLOTS = ((12, "Morning", "sun"), (17, "Afternoon", "cloud"), (21, "Evening", "sunset"),
          (24, "Night", "moon"))

SPARK_W, SPARK_H = 120, 34
RING_SIZE, RING_STROKE = 88, 9
METER_DAYS = 30           # a full stock meter is a month in the box


def icon(name, size=18):
    paths = _ICONS.get(name, _ICONS["file"])
    return (f"<svg class='mv-i' width='{size}' height='{size}' viewBox='0 0 24 24' fill='none' "
            f"stroke='currentColor' stroke-width='2' stroke-linecap='round' "
            f"stroke-linejoin='round' aria-hidden='true'>{paths}</svg>")


def chip(text, tone=""):
    return f"<span class='mv-chip {tone}'>{text}</span>"


def slot(at):
    """("Morning", "sun") for a dose at "08:00"."""
    hour = int(at.split(":")[0])
    return next((label, ic) for limit, label, ic in _SLOTS if hour < limit)


def slot_heading(label, ic, count):
    return (f"<div class='mv-slot'>{icon(ic, 16)}<span>{label}</span>"
            f"<em>{count} dose{'' if count == 1 else 's'}</em></div>")


def ring(done, total):
    """A progress ring: how many of today's doses are marked taken."""
    radius = (RING_SIZE - RING_STROKE) / 2
    around = 2 * 3.14159 * radius
    filled = around * (done / total if total else 0)
    mid = RING_SIZE / 2
    return (f"<svg class='mv-ring' width='{RING_SIZE}' height='{RING_SIZE}' "
            f"viewBox='0 0 {RING_SIZE} {RING_SIZE}' role='img' aria-label='{done} of {total} taken'>"
            f"<circle cx='{mid}' cy='{mid}' r='{radius}' fill='none' stroke='rgba(255,255,255,.18)' "
            f"stroke-width='{RING_STROKE}'/>"
            f"<circle cx='{mid}' cy='{mid}' r='{radius}' fill='none' stroke='#00FFAA' "
            f"stroke-width='{RING_STROKE}' stroke-linecap='round' "
            f"stroke-dasharray='{filled:.1f} {around:.1f}' transform='rotate(-90 {mid} {mid})'/>"
            f"<text x='50%' y='47%' text-anchor='middle' class='mv-ring-n'>{done}/{total}</text>"
            f"<text x='50%' y='66%' text-anchor='middle' class='mv-ring-l'>taken</text></svg>")


def hero(eyebrow, title, line, chips, figure=""):
    """The day's summary card: a line on the iris gradient and a figure on its right."""
    return (f"<div class='mv-hero ag-in'><div><div class='mv-eyebrow'>{eyebrow}</div>"
            f"<div class='mv-hero-t'>{title}</div><div class='mv-hero-l'>{line}</div>"
            f"<div class='mv-chips'>{''.join(chips)}</div></div>{figure}</div>")


def meter(fraction, tone):
    width = max(0.0, min(1.0, fraction)) * 100
    return (f"<div class='mv-meter {tone}'><span style='width:{width:.0f}%'></span></div>")


def sparkline(values, tone=""):
    """A tiny line of a test's numbers, oldest first. Empty for fewer than two numbers."""
    nums = [v for v in values if v is not None]
    if len(nums) < 2:
        return ""
    low, high = min(nums), max(nums)
    span = (high - low) or 1
    step = SPARK_W / (len(nums) - 1)
    pts = [(i * step, SPARK_H - 4 - (v - low) / span * (SPARK_H - 8)) for i, v in enumerate(nums)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    last_x, last_y = pts[-1]
    return (f"<svg class='mv-spark {tone}' width='{SPARK_W}' height='{SPARK_H}' "
            f"viewBox='-3 0 {SPARK_W + 6} {SPARK_H}' aria-hidden='true'>"
            f"<polyline points='{line}' fill='none' stroke-width='2' stroke-linejoin='round' "
            f"stroke-linecap='round'/><circle cx='{last_x:.1f}' cy='{last_y:.1f}' r='3.5'/></svg>")


def stat_row(items):
    """A row of small figures: [(number, label), ...]."""
    cells = "".join(f"<div><b>{n}</b><span>{label}</span></div>" for n, label in items)
    return f"<div class='mv-stats'>{cells}</div>"


CSS = """
<style>
/* ---- shared --------------------------------------------------------------------- */
.mv-i{flex:none;display:block}
.mv-chips{display:flex;flex-wrap:wrap;gap:.35rem;margin-top:.55rem}
.mv-chip{display:inline-flex;align-items:center;gap:.3rem;font-size:12px;font-weight:600;
  padding:.22rem .6rem;border-radius:9999px;background:var(--accent-soft);color:var(--ink);
  border:1px solid var(--lilac-line);white-space:nowrap}
.mv-chip.ok{background:var(--ok-soft);color:var(--ok);border-color:#BCE5CF}
.mv-chip.warn{background:var(--warn-soft);color:#7A4A06;border-color:#F7E0B5}
.mv-chip.bad{background:var(--danger-soft);color:#7A1710;border-color:#F6C9C4}
.mv-chip.mute{background:#F2F2F6;color:var(--soft);border-color:var(--line)}
.mv-stats{display:grid;grid-template-columns:repeat(3,1fr);gap:.6rem;margin:.2rem 0 1rem}
.mv-stats>div{background:var(--card);border:1px solid var(--line-soft);border-radius:18px;
  padding:.75rem .9rem;box-shadow:var(--sh-sm)}
.mv-stats b{display:block;font-size:22px;font-weight:700;color:var(--ink);letter-spacing:-.03em;line-height:1.1}
.mv-stats span{font-size:12px;color:var(--faint)}

/* a keyed container drawn as one card, its buttons inside it */
:is([class*="st-key-mv-dose"],[class*="st-key-mv-med"],[class*="st-key-mv-rec"],
    [class*="st-key-mv-panel"],[class*="st-key-mv-chat"]){
  background:var(--card);border:1px solid var(--line-soft);border-radius:20px;
  padding:.85rem .95rem;box-shadow:var(--sh-sm);gap:.55rem!important;
  transition:box-shadow .15s ease,border-color .15s ease}
:is([class*="st-key-mv-dose"],[class*="st-key-mv-med"],[class*="st-key-mv-rec"]):hover{
  box-shadow:var(--sh-md);border-color:var(--lilac-line)}
:is([class*="st-key-mv-dose"],[class*="st-key-mv-med"],[class*="st-key-mv-rec"],
    [class*="st-key-mv-panel"],[class*="st-key-mv-chat"]) :is(.stButton,.stDownloadButton,
    [data-testid="stFormSubmitButton"])>button{min-height:38px;padding:.3rem .9rem;font-size:14px}
/* Streamlit pulls each markdown block up by 1rem to cancel a paragraph's margin; these
   blocks have no paragraph, so inside a card the pull clipped the last line */
:is([class*="st-key-mv-dose"],[class*="st-key-mv-med"],[class*="st-key-mv-rec"],
    [class*="st-key-mv-panel"],[class*="st-key-mv-chat"]) [data-testid="stMarkdownContainer"]{
  margin-bottom:0!important}
:is([class*="st-key-mv-med"],[class*="st-key-mv-rec"],[class*="st-key-mv-panel"]) details{
  border-radius:14px!important;border-color:var(--line-soft)!important;background:#FAFAFC}

/* ---- Records: medication history (the Historian) --------------------------------- */
.mv-hist{display:flex;gap:.75rem;align-items:flex-start;padding:.75rem 0 .2rem;
  border-top:1px solid var(--line-soft)}
.mv-hist:first-child{border-top:0;padding-top:.2rem}
.mv-hist .mv-ic{width:38px;height:38px;border-radius:12px;display:grid;place-items:center;
  background:linear-gradient(135deg,#EEEDFD,#E2E0FC);color:var(--accent);flex:none}
.mv-hist:is(.stopped,.ended,.mentioned) .mv-ic{background:#F2F2F6;color:var(--faint)}
.mv-hist .body{flex:1;min-width:0}
.mv-hist .top{display:flex;align-items:center;gap:.5rem;flex-wrap:wrap}
.mv-hist .n{font-size:15.5px;font-weight:600;color:var(--ink);letter-spacing:-.02em}
.mv-hist .d{font-size:13.5px;color:var(--soft);margin-top:.15rem;line-height:1.45}
.mv-hist .d b{color:var(--ink);font-weight:600}
.mv-hist .d .since{color:var(--faint)}
.mv-hist details{margin-top:.45rem;border:1px solid var(--line-soft);border-radius:12px;
  background:#FAFAFC;padding:.35rem .65rem}
.mv-hist summary{cursor:pointer;font-size:12.5px;font-weight:600;color:var(--accent)}
.mv-tl{list-style:none;margin:.5rem 0 .2rem .35rem;padding:0 0 0 1rem;
  border-left:2px solid var(--lilac-line)}
.mv-tl li{position:relative;margin:0 0 .55rem;font-size:13px;color:var(--soft);line-height:1.4}
.mv-tl li::before{content:"";position:absolute;left:calc(-1rem - 5px);top:.32rem;width:8px;
  height:8px;border-radius:50%;background:var(--accent);box-shadow:0 0 0 2px #FAFAFC}
.mv-tl li:is(.mentioned,.continued)::before{background:var(--lilac-line)}
.mv-tl li.stopped::before{background:var(--faint)}
.mv-tl .when{font-weight:700;color:var(--ink)}
.mv-tl .act{font-weight:600;color:var(--ink)}
.mv-tl .src{color:var(--faint)}
.mv-tl q{display:block;font-style:italic;color:var(--soft);margin-top:.1rem;quotes:"“" "”"}

/* ---- Medicines: today ------------------------------------------------------------ */
.mv-hero{display:flex;align-items:center;justify-content:space-between;gap:1rem;
  border-radius:24px;padding:1.15rem 1.2rem;margin:.2rem 0 1rem;color:#fff;
  background:radial-gradient(110% 120% at 100% 0%,rgba(0,177,255,.30),transparent 55%),
    linear-gradient(140deg,#403CD5 0%,#232269 60%,#16165C 100%);
  box-shadow:0 18px 40px rgba(22,22,92,.25)}
.mv-eyebrow{font-size:11.5px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#00FFAA}
.mv-hero-t{font-size:24px;font-weight:700;letter-spacing:-.035em;line-height:1.15;margin-top:.2rem}
.mv-hero-l{font-size:14px;color:#D8D8E3;margin-top:.3rem}
.mv-hero-l b{color:#fff}
.mv-hero .mv-chip{background:rgba(255,255,255,.10);color:#fff;border-color:rgba(255,255,255,.18)}
.mv-hero .mv-chip.warn{background:rgba(255,196,77,.18);color:#FFE2A8;border-color:rgba(255,196,77,.35)}
.mv-hero .mv-chip.ok{background:rgba(0,255,170,.12);color:#8DFFD5;border-color:rgba(0,255,170,.30)}
.mv-ring{flex:none}
.mv-ring-n{font:700 20px var(--sans);fill:#fff;letter-spacing:-.03em}
.mv-ring-l{font:600 10px var(--sans);fill:#B1A6F6;text-transform:uppercase;letter-spacing:.08em}
.mv-slot{display:flex;align-items:center;gap:.45rem;margin:1.1rem 0 .45rem;color:var(--ink);
  font-size:13px;font-weight:700;letter-spacing:.02em}
.mv-slot .mv-i{color:var(--accent)}
.mv-slot em{font-style:normal;font-weight:500;color:var(--faint);margin-left:auto;font-size:12px}
[class*="st-key-mv-dose"]{padding:.6rem .75rem .6rem .9rem;border-left:4px solid var(--lilac-line)}
[class*="st-key-mv-dose"]:has(.mv-dose.taken){border-left-color:#34C38F}
[class*="st-key-mv-dose"]:has(.mv-dose.missed){border-left-color:var(--warn);background:#FFFCF5}
[class*="st-key-mv-dose"]:has(.mv-dose.due){border-left-color:var(--accent)}
[class*="st-key-mv-dose"]:has(.mv-dose.skipped){border-left-color:#C3C3D3}
.mv-dose{display:flex;align-items:center;gap:.7rem}
.mv-dose .mv-ic{width:38px;height:38px;border-radius:12px;display:grid;place-items:center;
  background:var(--accent-soft);color:var(--accent);flex:none}
.mv-dose.taken .mv-ic{background:var(--ok-soft);color:var(--ok)}
.mv-dose.missed .mv-ic{background:var(--warn-soft);color:var(--warn)}
.mv-dose.skipped .mv-ic{background:#F2F2F6;color:var(--faint)}
.mv-dose .n{font-size:15.5px;font-weight:600;color:var(--ink);letter-spacing:-.02em;line-height:1.25}
.mv-dose.taken .n,.mv-dose.skipped .n{color:var(--soft)}
.mv-dose .d{font-size:12.5px;color:var(--faint);margin-top:.1rem;line-height:1.4}
.mv-dose .d b{color:var(--ink);font-weight:700}
.mv-dose .mv-chip{font-size:11px;padding:.12rem .5rem;margin-left:.35rem;vertical-align:1px}
.mv-note{background:var(--card);border:1px solid var(--line-soft);border-radius:18px;
  padding:.75rem .9rem;margin-bottom:.5rem}
.mv-note .n{font-size:15px;font-weight:600;color:var(--ink)}
.mv-note .d{font-size:13px;color:var(--soft);margin-top:.15rem}
.mv-note .why{font-size:12px;color:var(--faint);margin-top:.25rem}
.mv-panel-h{display:flex;align-items:center;gap:.5rem;font-size:15px;font-weight:700;color:var(--ink)}
.mv-panel-h .mv-i{color:var(--accent)}
.mv-panel-s{font-size:12.5px;color:var(--faint);margin-top:-.2rem}

/* ---- Medicines: the list --------------------------------------------------------- */
.mv-med{display:flex;gap:.8rem}
.mv-med .mv-ic{width:44px;height:44px;border-radius:14px;display:grid;place-items:center;
  background:linear-gradient(135deg,#EEEDFD,#E2E0FC);color:var(--accent);flex:none}
.mv-med.stopped .mv-ic{background:#F2F2F6;color:var(--faint)}
.mv-med .body{flex:1;min-width:0}
.mv-med .n{font-size:16.5px;font-weight:600;color:var(--ink);letter-spacing:-.025em;line-height:1.25}
.mv-med.stopped .n{color:var(--soft)}
.mv-med .why{font-size:13px;color:var(--soft);margin-top:.1rem}
.mv-med .src{font-size:12px;color:var(--faint);margin-top:.5rem}
.mv-med .mv-chips{margin-top:.45rem}
.mv-stock{margin-top:.6rem}
.mv-meter{height:6px;border-radius:9999px;background:#ECECF3;overflow:hidden}
.mv-meter span{display:block;height:100%;border-radius:9999px;background:#34C38F}
.mv-meter.low span{background:#F5A524}.mv-meter.out span{background:var(--danger)}
.mv-stock .stock{font-size:12.5px;color:var(--soft);margin-top:.35rem}
.mv-stock .stock.low{color:#7A4A06;font-weight:600}
.mv-stock .stock.out{color:#7A1710;font-weight:600}

/* ---- Ask ------------------------------------------------------------------------- */
.mv-find{display:flex;gap:.75rem;background:var(--card);border:1px solid var(--line-soft);
  border-radius:20px;padding:.9rem .95rem;margin-bottom:.6rem;box-shadow:var(--sh-sm)}
.mv-find .mv-ic{width:36px;height:36px;border-radius:12px;display:grid;place-items:center;flex:none}
.mv-find.bad .mv-ic{background:var(--danger-soft);color:var(--danger)}
.mv-find.warn .mv-ic{background:var(--warn-soft);color:var(--warn)}
.mv-find.ok .mv-ic{background:var(--ok-soft);color:var(--ok)}
.mv-find .h{font-size:15px;font-weight:600;color:var(--ink);letter-spacing:-.02em;line-height:1.3}
.mv-find .tag{font-size:10.5px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;margin-bottom:.15rem}
.mv-find.bad .tag{color:var(--danger)}.mv-find.warn .tag{color:var(--warn)}.mv-find.ok .tag{color:var(--ok)}
.mv-find .b{font-size:13px;color:var(--soft);line-height:1.5;margin-top:.25rem}
.mv-find .b.askon{font-weight:500;margin-top:.6rem}
.mv-find .b.askon a{display:inline-flex;align-items:center;gap:.35rem;text-decoration:none;
  background:var(--accent-soft);color:var(--accent);border:1px solid var(--lilac-line);
  border-radius:9999px;padding:.3rem .75rem;font-weight:700}
.mv-find .b.askon a:hover{background:#E2E0FC}
.mv-chat-h{display:flex;align-items:center;gap:.65rem}
.mv-chat-h .av{width:40px;height:40px;border-radius:9999px;display:grid;place-items:center;color:#fff;
  background:linear-gradient(135deg,#403CD5,#16165C);flex:none}
.mv-chat-h b{display:block;font-size:15.5px;color:var(--ink);letter-spacing:-.02em}
.mv-chat-h span{font-size:12.5px;color:var(--faint)}
.bubble.q{margin-left:auto;max-width:85%;width:fit-content;border-radius:20px 20px 6px 20px}
.bubble.a{max-width:94%;border-radius:20px 20px 20px 6px;box-shadow:var(--sh-sm);border-color:var(--line-soft)}
.bubble .sos a,.mv-find .sos a{display:inline-flex;align-items:center;gap:.4rem;color:#fff!important;
  background:var(--danger);border-radius:9999px;padding:.4rem .9rem;text-decoration:none}
.bubble .sos{margin:.6rem 0 .25rem}
/* 911 is the call; the family contact is who to tell after it, so it is the quieter of the two */
.bubble .sos+.sos a{background:var(--danger-soft);color:var(--danger)!important;border:1px solid #F6C9C4;padding:.2rem .7rem}
.st-key-mv-examples button{min-height:34px!important;padding:.25rem .85rem!important;font-size:13px!important;
  background:var(--accent-soft)!important;border-color:var(--lilac-line)!important;color:var(--ink)!important}
.st-key-mv-examples button:hover{background:#E2E0FC!important}

/* ---- Records --------------------------------------------------------------------- */
.mv-tiles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.6rem;margin:.3rem 0 .8rem}
.mv-tile{background:var(--card);border:1px solid var(--line-soft);border-radius:18px;
  padding:.8rem .9rem;box-shadow:var(--sh-sm)}
.mv-tile .t{font-size:12.5px;font-weight:600;color:var(--soft);display:flex;align-items:center;gap:.4rem}
.mv-tile .t .mv-chip{font-size:10.5px;padding:.08rem .45rem;margin-left:auto}
.mv-tile .v{font-size:24px;font-weight:700;color:var(--ink);letter-spacing:-.035em;margin-top:.2rem;line-height:1.1}
.mv-tile .v small{font-size:12px;font-weight:500;color:var(--faint);margin-left:.25rem;letter-spacing:0}
.mv-tile .row{display:flex;align-items:flex-end;justify-content:space-between;gap:.5rem}
.mv-tile .s{font-size:11.5px;color:var(--faint);margin-top:.3rem}
.mv-tile .s b{font-weight:700}.mv-tile .s b.up{color:#7A4A06}.mv-tile .s b.down{color:var(--accent)}
.mv-spark polyline{stroke:var(--accent)}.mv-spark circle{fill:var(--accent);stroke:#fff;stroke-width:2}
.mv-spark.warn polyline{stroke:#D97706}.mv-spark.warn circle{fill:#D97706}
.mv-month{display:flex;align-items:center;gap:.5rem;margin:1.2rem 0 .5rem;font-size:13px;
  font-weight:700;color:var(--ink)}
.mv-month::after{content:"";flex:1;height:1px;background:var(--line)}
.mv-month em{font-style:normal;font-weight:500;color:var(--faint);font-size:12px}
.mv-rec{display:flex;gap:.8rem}
.mv-rec .mv-ic{width:42px;height:42px;border-radius:14px;display:grid;place-items:center;flex:none;
  background:var(--accent-soft);color:var(--accent)}
.mv-rec .mv-ic.k-lab{background:#E6F7FF;color:#0369A1}
.mv-rec .mv-ic.k-prescription{background:#EEEDFD;color:#403CD5}
.mv-rec .mv-ic.k-imaging{background:#F3E8FF;color:#7E22CE}
.mv-rec .mv-ic.k-visit{background:#E7FBF3;color:#067647}
.mv-rec .mv-ic.k-bill{background:#FEF6E7;color:#B45309}
.mv-rec .body{flex:1;min-width:0}
.mv-rec .top{display:flex;align-items:center;gap:.4rem;flex-wrap:wrap}
.mv-rec .kind{font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--faint)}
.mv-rec .when{font-size:12px;color:var(--faint);margin-left:auto;white-space:nowrap}
.mv-rec .title{font-size:16px;font-weight:600;color:var(--ink);letter-spacing:-.025em;line-height:1.3;margin-top:.15rem}
.mv-rec .who{font-size:13px;color:var(--soft);margin-top:.1rem}
.mv-rec .sum{font-size:13.5px;color:var(--soft);margin-top:.4rem;line-height:1.5}
.mv-rec .labs{margin-top:.6rem;display:grid;grid-template-columns:auto 1fr;font-size:13px;
  border:1px solid var(--line-soft);border-radius:14px;overflow:hidden}
.mv-rec .labs>*{padding:.38rem .7rem;border-bottom:1px solid var(--line-soft)}
.mv-rec .labs>b{color:var(--ink);font-weight:600;background:#FAFAFC}
.mv-rec .labs>span{color:var(--soft)}
.mv-rec .labs>:nth-last-child(-n+2){border-bottom:none}
.mv-rec .labsby,.mv-rec .provwhy,.mv-rec .nofile{font-size:11.5px;color:var(--faint);margin-top:.4rem}
@media (max-width: 640px){ .mv-tiles{grid-template-columns:1fr} .mv-hero-t{font-size:20px} }
</style>
"""
