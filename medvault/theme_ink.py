"""Tallyguard's "Ink and tone" theme, loaded last so every rule here wins.

This is the identity from Assignment 11, carried into the tool: black ink on white paper,
screentone dots instead of gradients, hard offset shadows instead of soft glows, and the
speech balloon as the mark. ui.CSS keeps the layout; ui_kit.CSS and agentsui.CSS keep their
components; this file decides colour, type, corners and shadows.

Type, all from Google Fonts:
  Dela Gothic One        display: the wordmark, page headlines, the card's name
  Atkinson Hyperlegible  reading: everything a worried person has to read, chosen for
                         legibility (it was drawn for the Braille Institute)
  Atkinson ... Mono      figures: dollar amounts, doses, dates, counts
  Shantell Sans          the balloon voice, used sparingly

Colour: ink #111111, graphite #4A4A4A, tone #7A7A7A (dots and rules only), page white.
Status colours stay: red for an allergy and for 911, amber for "check this", green for a
dose taken. Those are signals, not decoration, and a monochrome emergency card would make
a penicillin allergy look like any other line.
"""

INK = "#111111"
GRAPHITE = "#4A4A4A"
TONE = "#7A7A7A"
TONE20 = "#D4D4D4"

import logo

FONTS = ("https://fonts.googleapis.com/css2?family=Dela+Gothic+One"
         "&family=Atkinson+Hyperlegible+Next:wght@400;500;600;700"
         "&family=Atkinson+Hyperlegible+Mono:wght@400;500;600;700"
         "&family=Shantell+Sans:wght@500;700&display=swap")

CSS = """
<style>
@import url('__FONTS__');

:root{
  --ink:#111111; --soft:#3A3A3A; --faint:#595959;
  --line:#CFCFCF; --line-soft:#E2E2E2;
  --bg:#FFFFFF; --card:#FFFFFF;
  --accent:#111111; --accent-bright:#333333; --accent-strong:#111111; --accent-deep:#111111;
  --focus:#111111; --accent-soft:#F1F1F1;
  --sans:'Atkinson Hyperlegible Next','Atkinson Hyperlegible',ui-sans-serif,system-ui,-apple-system,
    'Segoe UI',Roboto,sans-serif;
  --display:'Dela Gothic One','Atkinson Hyperlegible Next',sans-serif;
  --mono:'Atkinson Hyperlegible Mono',ui-monospace,Menlo,monospace;
  --hand:'Shantell Sans','Atkinson Hyperlegible Next',sans-serif;
  --sh-sm:none; --sh-md:3px 3px 0 #111111; --sh-lg:5px 5px 0 #111111;
  --r:8px; --r-lg:10px; --r-xl:14px;
  --iris-canvas:#111111; --iris-shadow:#111111; --iris-glow:#111111;
  --lilac:#D4D4D4; --cyan:#FFFFFF; --mint:#FFFFFF; --teal:#FFFFFF; --ash:#D4D4D4;
  --lilac-line:#BDBDBD;
  --tone:radial-gradient(#111111 1.1px,transparent 1.4px);
}

/* ---- type -------------------------------------------------------------------- */
html,body,.stApp,.stApp :is(p,li,span,div,label,input,textarea,button,a,td,th,summary){
  font-family:var(--sans)}
.stApp [data-testid="stIconMaterial"]{font-family:"Material Symbols Rounded"!important}
.stApp{background:#FFFFFF}
h1,h2,h3,.panelhead,.idcard .who,.mv-hero-t,.hero h1,.mvname{
  font-family:var(--display)!important;font-weight:400!important;letter-spacing:0!important}
/* Streamlit wraps a heading's text in a span, which the reading-font rule above would catch */
:is(h1,h2,h3,.panelhead,.idcard .who,.mv-hero-t) :is(span,div,a,p){font-family:inherit!important;
  font-weight:inherit!important}
.rec .title,.med .n,.whoami .nm,.ag-card .ag-n,.hit .h,.feature h3,.step h4{
  font-weight:700!important;letter-spacing:-.01em}
.mvlockup{display:inline-flex;align-items:center;gap:.45rem}
.mvname{line-height:1}
/* figures: the numbers a bill or a dose depends on */
.mv-stats b,.mv-tile .v,.idcard .cell .v,.mv-ring-n,.whoami .count,.appbar .count,
.mv-hero-l b,.mv-chip,.badge{font-family:var(--mono)!important;letter-spacing:0}
.mv-stats b{font-weight:700}

/* section headings become caption tabs, the black box a manga panel labels itself with */
.sect{width:fit-content;background:var(--ink);color:#FFFFFF!important;padding:.34rem .62rem;
  border-radius:0;font-family:var(--mono)!important;font-weight:600;letter-spacing:.07em;
  font-size:11.5px}
.sect::before{display:none}

/* ---- the signed-out page: paper, ink and a corner of screentone --------------- */
.stApp:not(:has([role="tablist"])){background:#FFFFFF}
.stApp:not(:has([role="tablist"]))::before{content:"";position:fixed;top:0;right:0;width:46vw;
  height:62vh;background-image:var(--tone);background-size:9px 9px;opacity:.16;
  -webkit-mask-image:radial-gradient(120% 100% at 100% 0%,#000 25%,transparent 70%);
  mask-image:radial-gradient(120% 100% at 100% 0%,#000 25%,transparent 70%);
  pointer-events:none;z-index:0}
.navbar .mvname{color:var(--ink)!important;font-size:24px!important}
.navbar .links .cta{background:var(--ink);color:#FFFFFF;border-radius:6px;
  box-shadow:3px 3px 0 #7A7A7A;padding:.55rem 1.1rem}
.navbar .links .cta:hover{transform:translate(-1px,-1px);box-shadow:4px 4px 0 #7A7A7A}
.navbar .links .free{color:var(--ink);background:#FFFFFF;border:1.5px solid var(--ink);
  border-radius:999px;font-family:var(--mono)}
.eyebrow{color:#FFFFFF;background:var(--ink);border:0;border-radius:0;box-shadow:none;
  font-family:var(--mono);letter-spacing:.07em}
.eyebrow i{background:#FFFFFF;box-shadow:none;border-radius:0}
/* Dela Gothic's ascent and descent are tall: at a tight line height the black highlight on
   one line covered the bottom of the line above it */
.hero h1{color:var(--ink);line-height:1.3}
.hero h1 em{font-family:var(--display)!important;font-style:normal;color:#FFFFFF;background:var(--ink);
  -webkit-text-fill-color:#FFFFFF;padding:0 .14em;
  -webkit-box-decoration-break:clone;box-decoration-break:clone}
.hero p.lead{color:var(--soft)}
.ticks span{color:var(--ink);background:#FFFFFF;border:1.5px solid var(--ink);
  border-radius:999px;box-shadow:none;font-weight:600}
.ticks svg{display:none}
.ticks{margin-bottom:1.1rem}
.ticks span::before{content:"=";font-family:var(--mono);font-weight:700;margin-right:.15rem}

/* the sign-in panel and the feature cards are comic panels on the paper */
div[data-testid="stVerticalBlockBorderWrapper"]:has(> div >
  div[data-testid="stVerticalBlock"] > div[data-testid="element-container"] >
  div[data-testid="stMarkdown"] .panelmark),
div[data-testid="stVerticalBlock"]:not([data-testid="stVerticalBlockBorderWrapper"] *):has(
  > .element-container .panelmark){
  border:2px solid var(--ink)!important;border-radius:10px!important;
  box-shadow:6px 6px 0 #111111!important;background:#FFFFFF}
.feature,.step,.ag-card{border:2px solid var(--ink)!important;border-radius:10px;
  box-shadow:4px 4px 0 #111111;background:#FFFFFF}
.feature .ic,.ag-card .ag-g{border-radius:8px;background:var(--ink)!important;color:#FFFFFF!important}
.feature .ic svg,.ag-card .ag-g svg{color:#FFFFFF;stroke:#FFFFFF}
.step .n{background:var(--ink);color:#FFFFFF;border-radius:0;font-family:var(--mono)}
.stApp:not(:has([role="tablist"])) .sect{color:#FFFFFF!important}
.stApp:not(:has([role="tablist"])) [data-testid="stCaptionContainer"],
.stApp:not(:has([role="tablist"])) [data-testid="stCaptionContainer"] *{color:var(--faint)!important}
.ag-badge{background:#FFFFFF;border:1.5px solid var(--ink)!important;color:var(--ink)}
.ag-badge .ag-note,.ag-badge .ag-role{color:var(--soft)}
.sitefoot{border-top:2px solid var(--ink);color:var(--soft)}
.sitefoot .mvname,.sitefoot b{color:var(--ink)!important}

/* ---- inside the app ---------------------------------------------------------- */
.whoami{border:2px solid var(--ink)!important;border-radius:10px;box-shadow:3px 3px 0 #111111}
.whoami .av{background:var(--ink);border-radius:50%;font-family:var(--mono)}
.whoami .out{color:var(--ink);text-decoration:underline;text-underline-offset:3px}
.whoami .count,.appbar .count{background:#FFFFFF;color:var(--ink);border:1.5px solid var(--ink)}

/* the emergency card: black, with screentone fading in from the corner */
.idcard{background:#111111;color:#FFFFFF;border-radius:12px;box-shadow:6px 6px 0 #7A7A7A;
  position:relative;overflow:hidden}
.idcard::after{content:"";position:absolute;inset:0;pointer-events:none;
  background-image:radial-gradient(#FFFFFF 1.1px,transparent 1.4px);background-size:8px 8px;
  opacity:.22;-webkit-mask-image:radial-gradient(90% 120% at 100% 0%,#000 20%,transparent 62%);
  mask-image:radial-gradient(90% 120% at 100% 0%,#000 20%,transparent 62%)}
.idcard .brandline{color:#FFFFFF;opacity:1;font-family:var(--mono);letter-spacing:.08em}
.idcard .cell{background:#111111;border:1.5px solid #FFFFFF;border-radius:6px;position:relative;z-index:1}
.idcard .who,.idcard .sub,.idcard .grid{position:relative;z-index:1}

/* cards drawn by the newer screens: one ink outline, a hard shadow on the ones you act on */
:is([class*="st-key-mv-dose"],[class*="st-key-mv-med"],[class*="st-key-mv-rec"],
    [class*="st-key-mv-panel"],[class*="st-key-mv-chat"]){
  border:2px solid var(--ink)!important;border-radius:10px!important;box-shadow:3px 3px 0 #111111}
:is([class*="st-key-mv-dose"],[class*="st-key-mv-med"],[class*="st-key-mv-rec"]):hover{
  box-shadow:5px 5px 0 #111111;transform:translate(-1px,-1px)}
[class*="st-key-mv-dose"]{border-left-width:6px!important}
[class*="st-key-mv-dose"]:has(.mv-dose.due){border-left-color:var(--ink)!important}
[class*="st-key-mv-dose"]:has(.mv-dose.skipped){border-left-color:#9A9A9A!important;
  border-style:dashed!important;box-shadow:none!important}
.rec,.med,.mv-stats>div,.mv-tile,.mv-note,.mv-find,.hit,.bubble.a{
  border:2px solid var(--ink)!important;border-radius:10px!important;box-shadow:3px 3px 0 #111111}
.hit.bad,.mv-find.bad{border-color:#7A1710!important;box-shadow:3px 3px 0 #7A1710}
/* the bill check speaks in the brand's balloons: a shout where nothing backs a line */
.hit.shout,.hit.calm{position:relative;padding-right:88px!important}
.hit.shout::after,.hit.calm::after{content:"";position:absolute;top:10px;right:12px;width:64px;
  height:64px;background:no-repeat center/contain}
.hit.shout::after{background-image:__SHOUT__}
.hit.calm::after{width:46px;height:46px;top:14px;right:20px;background-image:__CALM__}
.empty{border:2px dashed var(--ink);border-radius:10px}
div[data-testid="stMetric"]{border:2px solid var(--ink);border-radius:10px}
div[data-testid="stFileUploader"]{border-radius:10px}
div[data-testid="stFileUploader"] section{border:2px dashed var(--ink)!important;border-radius:10px!important}
[data-testid="stExpander"] details{border:1.5px solid var(--ink)!important;border-radius:8px!important}
[data-testid="stExpanderDetails"]{border-color:var(--line)!important}
:is([class*="st-key-mv-med"],[class*="st-key-mv-rec"],[class*="st-key-mv-panel"]) details{
  background:#FFFFFF!important;border-color:var(--ink)!important}
.bubble.q{background:var(--ink)!important;color:#FFFFFF!important;border-color:var(--ink)!important}
.mv-chat-h .av{background:var(--ink)!important;border-radius:50%}
.ag-relay,.ag-relay.busy{border-color:var(--ink)!important;border-radius:8px}
.ag-bar{background:#E2E2E2}
.bubble.q *{color:#FFFFFF!important}

/* icons in tinted squares become ink on white, the record kinds told apart by shape */
.mv-ic,.mv-rec .mv-ic[class*="k-"]{background:#FFFFFF!important;color:var(--ink)!important;
  border:1.5px solid var(--ink);border-radius:8px!important}
.mv-hist:is(.stopped,.ended,.mentioned) .mv-ic{color:#7A7A7A!important;border-color:#9A9A9A}
.mv-dose.taken .mv-ic{background:var(--ok-soft)!important;color:var(--ok)!important;border-color:var(--ok)}
.mv-panel-h .mv-i,.mv-slot .mv-i{color:var(--ink)}
.mv-tl{border-left-color:var(--ink)!important}
.mv-tl li::before{background:var(--ink)!important;box-shadow:0 0 0 2px #FFFFFF!important}
.mv-tl li:is(.mentioned,.continued)::before{background:#FFFFFF!important;border:1.5px solid var(--ink)}
.mv-hist summary,.mv-tile .s b.down{color:var(--ink)!important}
.mv-spark polyline{stroke:var(--ink)!important}
.mv-spark circle{fill:var(--ink)!important}
.mv-meter{background:#FFFFFF;border:1.5px solid var(--ink);height:10px}
.mv-meter span{background-image:var(--tone);background-size:5px 5px;background-color:#FFFFFF;
  border-right:1.5px solid var(--ink);border-radius:0}
.mv-chip{border-radius:999px;background:#FFFFFF;border:1.5px solid var(--ink)}
.mv-chip.mute{background:#FFFFFF;color:var(--soft);border-color:#9A9A9A}
.mv-find .b.askon a,.st-key-mv-examples button{background:#FFFFFF!important;
  border:1.5px solid var(--ink)!important;color:var(--ink)!important}
.mv-find .b.askon a:hover,.st-key-mv-examples button:hover{background:var(--ink)!important;
  color:#FFFFFF!important}

/* the medicines day card: black panel, tone in the corner, the ring in white */
.mv-hero{background:#111111!important;box-shadow:6px 6px 0 #7A7A7A!important;border-radius:12px;
  position:relative;overflow:hidden}
.mv-hero::after{content:"";position:absolute;inset:0;pointer-events:none;
  background-image:radial-gradient(#FFFFFF 1.1px,transparent 1.4px);background-size:8px 8px;
  opacity:.2;-webkit-mask-image:radial-gradient(80% 140% at 100% 0%,#000 15%,transparent 60%);
  mask-image:radial-gradient(80% 140% at 100% 0%,#000 15%,transparent 60%)}
.mv-hero>*{position:relative;z-index:1}
.mv-eyebrow{color:#FFFFFF!important;font-family:var(--mono);letter-spacing:.08em}
.mv-hero-l{color:#D4D4D4!important}
.mv-ring-l{fill:#D4D4D4!important}
.mv-hero .mv-chip{background:#111111;color:#FFFFFF;border-color:#FFFFFF}

/* buttons: square-ish, ink, with the hard shadow that says "press me" */
:is(.stButton,.stDownloadButton)>button,button[kind="primaryFormSubmit"],
button[kind="secondaryFormSubmit"]{border-radius:6px!important;font-weight:700!important;
  border:2px solid var(--ink)!important;color:var(--ink)!important;background:#FFFFFF!important;
  box-shadow:2px 2px 0 #111111!important}
:is(.stButton,.stDownloadButton)>button:hover,button[kind="secondaryFormSubmit"]:hover{
  transform:translate(-1px,-1px);box-shadow:3px 3px 0 #111111!important}
:is(.stButton,.stDownloadButton)>button:active{transform:translate(1px,1px);box-shadow:none!important}
:is(.stButton,.stDownloadButton)>button[kind="primary"],button[kind="primaryFormSubmit"]{
  background:var(--ink)!important;color:#FFFFFF!important;border-color:var(--ink)!important;
  box-shadow:3px 3px 0 #7A7A7A!important}
:is(.stButton,.stDownloadButton)>button[kind="primary"] *,button[kind="primaryFormSubmit"] *{
  color:#FFFFFF!important}
:is(.stButton,.stDownloadButton)>button[kind="primary"]:hover,button[kind="primaryFormSubmit"]:hover{
  background:#2A2A2A!important;box-shadow:4px 4px 0 #7A7A7A!important}
div[data-baseweb="input"],div[data-baseweb="select"]>div,div[data-baseweb="textarea"],
[data-testid="stTextInputRootElement"],[data-testid="stTextAreaRootElement"]{
  border-radius:6px!important;border:1.5px solid var(--ink)!important}
:focus-visible{outline:3px solid #111111!important;outline-offset:2px}
div[data-testid="stAlert"]{border-radius:8px;border-width:1.5px}
/* an info note is ink on paper; warnings and errors keep their colour, they are signals */
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]){background:#FFFFFF!important;
  border:1.5px solid var(--ink);border-radius:8px;box-shadow:3px 3px 0 #111111}
[data-testid="stAlertContentInfo"],[data-testid="stAlertContentInfo"] *{color:var(--ink)!important}

/* ---- navigation: a black bar on a phone, a black rail on a laptop ------------- */
[role="tablist"]{background:#111111!important;border-top:none!important;box-shadow:none!important}
[role="tablist"] [role="tab"] p{color:#D4D4D4!important}
[role="tablist"] [role="tab"]::before{background:#D4D4D4}
[role="tablist"] [role="tab"][aria-selected="true"] p{color:#FFFFFF!important}
[role="tablist"] [role="tab"][aria-selected="true"]::before{background:#FFFFFF}
@media (min-width: 900px){
  [role="tablist"]{background:#111111!important;border-right:none!important;box-shadow:none!important}
  [role="tablist"]::before{background:#FFFFFF}
  [role="tablist"]::after{color:#FFFFFF;font-family:var(--display)!important;font-weight:400!important;
    letter-spacing:0!important;font-size:20px!important}
  [role="tablist"] [role="tab"]{border-radius:6px}
  [role="tablist"] [role="tab"]:hover{background:rgba(255,255,255,.08)!important}
  [role="tablist"] [role="tab"][aria-selected="true"]{background:#FFFFFF!important;
    box-shadow:3px 3px 0 #7A7A7A}
  [role="tablist"] [role="tab"][aria-selected="true"] p{color:#111111!important;font-weight:700}
  [role="tablist"] [role="tab"][aria-selected="true"]::before{background:#111111}
}
</style>
""".replace("__FONTS__", FONTS).replace("__SHOUT__", logo.css_url(logo.shout())).replace(
    "__CALM__", logo.css_url(logo.mark(size=48)))
