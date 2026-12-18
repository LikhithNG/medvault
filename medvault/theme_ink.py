"""Tallyguard inside the app: the same brand, speaking quietly. Loaded last, so it wins.

The website and the posts use the brand's loud voice: comic panels, screentone and a balloon
that shouts. Inside the app a family is dealing with an illness, so this theme keeps what
makes it Tallyguard - black ink on white, the balloon mark, legible type - and leaves the
comic devices out. ui.CSS keeps the layout; ui_kit.CSS and agentsui.CSS keep their
components; this file decides colour, type, corners and shadows.

Type, all from Google Fonts:
  Atkinson Hyperlegible  everything a worried person reads, headings included; it was
                         drawn for the Braille Institute, for low-vision readers
  Atkinson ... Mono      figures: dollar amounts, doses, dates, counts
  Dela Gothic One        the wordmark only, so the name looks the same as on the website

Colour: ink #111111 for text, the logo and the main action; greys for everything that
supports it; white cards on a light grey page. Status colours are kept and are the only
colour on screen: red for an allergy, a missing record and 911, amber for "check this",
green for a dose taken or a line that matches. They are signals, not decoration.
"""

INK = "#111111"
GRAPHITE = "#4A4A4A"

FONTS = ("https://fonts.googleapis.com/css2?family=Dela+Gothic+One"
         "&family=Atkinson+Hyperlegible+Next:wght@400;500;600;700"
         "&family=Atkinson+Hyperlegible+Mono:wght@400;500;600;700&display=swap")

CSS = """
<style>
@import url('__FONTS__');

:root{
  --ink:#111111; --soft:#4A4A4A; --faint:#5E5E5E;
  --line:#E3E3E3; --line-soft:#F0F0F0;
  --bg:#F6F6F6; --card:#FFFFFF;
  --accent:#111111; --accent-bright:#3A3A3A; --accent-strong:#111111; --accent-deep:#111111;
  --focus:#111111; --accent-soft:#EFEFEF;
  --sans:'Atkinson Hyperlegible Next','Atkinson Hyperlegible',ui-sans-serif,system-ui,-apple-system,
    'Segoe UI',Roboto,sans-serif;
  --logo:'Dela Gothic One','Atkinson Hyperlegible Next',sans-serif;
  --mono:'Atkinson Hyperlegible Mono',ui-monospace,Menlo,monospace;
  --sh-sm:0 1px 2px rgba(17,17,17,.05);
  --sh-md:0 2px 4px rgba(17,17,17,.04),0 8px 24px rgba(17,17,17,.06);
  --sh-lg:0 18px 44px rgba(17,17,17,.12);
  --r:12px; --r-lg:16px; --r-xl:20px;
  --iris-canvas:#111111; --iris-shadow:#111111; --iris-glow:#3A3A3A;
  --lilac:#E3E3E3; --cyan:#FFFFFF; --mint:#FFFFFF; --teal:#FFFFFF; --ash:#E3E3E3;
  --lilac-line:#D4D4D4;
}

/* ---- type -------------------------------------------------------------------- */
html,body,.stApp,.stApp :is(p,li,span,div,label,input,textarea,button,a,td,th,summary){
  font-family:var(--sans)}
.stApp [data-testid="stIconMaterial"]{font-family:"Material Symbols Rounded"!important}
.stApp{background:var(--bg)}
.stApp:not(:has([role="tablist"])){background:#FFFFFF}
h1,h2,h3,.panelhead,.idcard .who,.mv-hero-t,.hero h1{
  font-family:var(--sans)!important;font-weight:700!important;letter-spacing:-.02em!important}
/* Streamlit wraps a heading's text in a span, which the reading-font rule above would catch */
:is(h1,h2,h3,.panelhead,.idcard .who,.mv-hero-t) :is(span,div,a,p){font-family:inherit!important;
  font-weight:inherit!important}
.rec .title,.med .n,.whoami .nm,.ag-card .ag-n,.hit .h,.feature h3,.step h4{
  font-weight:700!important;letter-spacing:-.01em}
.mvlockup{display:inline-flex;align-items:center;gap:.45rem}
.mvname{font-family:var(--logo)!important;font-weight:400!important;letter-spacing:0!important;
  line-height:1}
/* figures: the numbers a bill or a dose depends on */
.mv-stats b,.mv-tile .v,.idcard .cell .v,.mv-ring-n,.whoami .count,.appbar .count,
.mv-hero-l b,.mv-chip,.badge{font-family:var(--mono)!important;letter-spacing:0}
.mv-stats b{font-weight:700}

/* section headings: a small grey label, not a heading that competes with the content */
.sect{width:fit-content;background:none;color:var(--faint)!important;padding:0;
  font-family:var(--mono)!important;font-weight:600;letter-spacing:.08em;font-size:11.5px;
  text-transform:uppercase}
.sect::before{display:none}

/* ---- the signed-out page ---------------------------------------------------- */
.navbar .mvname{color:var(--ink)!important;font-size:22px!important}
.navbar .links .cta{background:var(--ink);color:#FFFFFF;border-radius:10px;box-shadow:var(--sh-sm);
  padding:.55rem 1.1rem}
.navbar .links .cta:hover{background:#2A2A2A}
.navbar .links .free{color:var(--soft);background:#F3F3F3;border:1px solid var(--line);
  border-radius:999px;font-family:var(--mono)}
.eyebrow{color:var(--soft);background:#F3F3F3;border:1px solid var(--line);border-radius:999px;
  box-shadow:none;font-family:var(--mono);letter-spacing:.06em}
.eyebrow i{background:var(--ink);box-shadow:none}
.hero h1{color:var(--ink);line-height:1.08;letter-spacing:-.03em!important}
.hero h1 em{font-style:normal;background:none!important;-webkit-background-clip:border-box!important;
  background-clip:border-box!important;color:#6A6A6A;-webkit-text-fill-color:#6A6A6A}
.hero p.lead{color:var(--soft)}
.ticks span{color:var(--ink);background:#FFFFFF;border:1px solid var(--line);
  border-radius:999px;box-shadow:var(--sh-sm);font-weight:600}
.ticks svg{display:none}
.ticks{margin-bottom:1.1rem}
.ticks span::before{content:"=";font-family:var(--mono);font-weight:700;margin-right:.15rem}

/* the sign-in panel and the feature cards: white cards with a soft lift */
div[data-testid="stVerticalBlockBorderWrapper"]:has(> div >
  div[data-testid="stVerticalBlock"] > div[data-testid="element-container"] >
  div[data-testid="stMarkdown"] .panelmark),
div[data-testid="stVerticalBlock"]:not([data-testid="stVerticalBlockBorderWrapper"] *):has(
  > .element-container .panelmark){
  border:1px solid var(--line)!important;border-radius:16px!important;
  box-shadow:var(--sh-md)!important;background:#FFFFFF}
.feature,.step,.ag-card{border:1px solid var(--line)!important;border-radius:14px;
  box-shadow:var(--sh-sm);background:#FFFFFF}
.feature .ic,.ag-card .ag-g{border-radius:10px;background:#F1F1F1!important;color:var(--ink)!important}
.feature .ic svg,.ag-card .ag-g svg{color:var(--ink);stroke:var(--ink)}
.step .n{background:var(--ink);color:#FFFFFF;border-radius:999px;font-family:var(--mono)}
.stApp:not(:has([role="tablist"])) [data-testid="stCaptionContainer"],
.stApp:not(:has([role="tablist"])) [data-testid="stCaptionContainer"] *{color:var(--faint)!important}
.ag-badge{background:#FFFFFF;border:1px solid var(--line)!important;color:var(--ink)}
.ag-badge .ag-note,.ag-badge .ag-role{color:var(--soft)}
.sitefoot{border-top:1px solid var(--line);color:var(--soft)}
.sitefoot .mvname,.sitefoot b{color:var(--ink)!important}

/* ---- inside the app ---------------------------------------------------------- */
.whoami{border:1px solid var(--line)!important;border-radius:14px;box-shadow:var(--sh-sm);
  background:#FFFFFF}
.whoami .av{background:var(--ink);border-radius:50%;font-family:var(--mono)}
.whoami .out{color:var(--ink);text-decoration:underline;text-underline-offset:3px}
.whoami .count,.appbar .count{background:#F1F1F1;color:var(--ink);border:1px solid var(--line)}

/* the emergency card stays black: it is the one screen shown to a stranger at the ER desk */
.idcard{background:#111111;color:#FFFFFF;border-radius:18px;box-shadow:var(--sh-lg)}
.idcard::after{display:none}
.idcard .brandline{color:#BDBDBD;opacity:1;font-family:var(--mono);letter-spacing:.08em}
.idcard .cell{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.16);
  border-radius:10px}

/* cards drawn by the newer screens */
:is([class*="st-key-mv-dose"],[class*="st-key-mv-med"],[class*="st-key-mv-rec"],
    [class*="st-key-mv-panel"],[class*="st-key-mv-chat"]){
  border:1px solid var(--line)!important;border-radius:14px!important;box-shadow:var(--sh-sm);
  background:#FFFFFF}
:is([class*="st-key-mv-dose"],[class*="st-key-mv-med"],[class*="st-key-mv-rec"]):hover{
  box-shadow:var(--sh-md)}
[class*="st-key-mv-dose"]{border-left-width:4px!important}
[class*="st-key-mv-dose"]:has(.mv-dose.due){border-left-color:var(--ink)!important}
[class*="st-key-mv-dose"]:has(.mv-dose.skipped){border-left-color:#BDBDBD!important;
  border-style:dashed!important;box-shadow:none!important}
.rec,.med,.mv-stats>div,.mv-tile,.mv-note,.mv-find,.bubble.a{
  border:1px solid var(--line)!important;border-radius:14px!important;box-shadow:var(--sh-sm)}
/* a finding keeps a coloured edge, so the urgent ones are found without reading */
.mv-find.bad{border-left:4px solid var(--danger)!important}
.mv-find.warn{border-left:4px solid var(--warn)!important}
.mv-find.ok{border-left:4px solid var(--ok)!important}
/* the bill check's verdicts keep ui.CSS's status colours: red, amber, green */
.hit{border-radius:12px!important}
.empty{border:1.5px dashed #CFCFCF;border-radius:14px}
div[data-testid="stMetric"]{border:1px solid var(--line);border-radius:14px;background:#FFFFFF}
div[data-testid="stFileUploader"]{border-radius:14px}
div[data-testid="stFileUploader"] section{border:1.5px dashed #CFCFCF!important;
  border-radius:14px!important;background:#FAFAFA}
[data-testid="stExpander"] details{border:1px solid var(--line)!important;border-radius:12px!important;
  background:#FFFFFF}
[data-testid="stExpanderDetails"]{border-color:var(--line)!important}
.bubble.q{background:var(--ink)!important;color:#FFFFFF!important;border-color:var(--ink)!important}
.bubble.q *{color:#FFFFFF!important}
.mv-chat-h .av{background:var(--ink)!important;border-radius:50%}
.ag-relay,.ag-relay.busy{border-color:var(--line)!important;border-radius:10px}
.ag-bar{background:#E8E8E8}

/* icons sit in light grey squares; the kind of record is said in words beside it */
.mv-ic,.mv-rec .mv-ic[class*="k-"]{background:#F1F1F1!important;color:var(--ink)!important;
  border:0;border-radius:10px!important}
.mv-hist:is(.stopped,.ended,.mentioned) .mv-ic{color:#8A8A8A!important}
.mv-dose.taken .mv-ic{background:var(--ok-soft)!important;color:var(--ok)!important}
.mv-find.bad .mv-ic{background:var(--danger-soft)!important;color:var(--danger)!important}
.mv-find.warn .mv-ic{background:var(--warn-soft)!important;color:var(--warn)!important}
.mv-find.ok .mv-ic{background:var(--ok-soft)!important;color:var(--ok)!important}
.mv-panel-h .mv-i,.mv-slot .mv-i{color:var(--ink)}
.mv-tl{border-left-color:var(--line)!important}
.mv-tl li::before{background:var(--ink)!important;box-shadow:0 0 0 3px #FFFFFF!important}
.mv-tl li:is(.mentioned,.continued)::before{background:#FFFFFF!important;border:1.5px solid var(--ink)}
.mv-hist summary,.mv-tile .s b.down{color:var(--ink)!important}
.mv-spark polyline{stroke:var(--ink)!important}
.mv-spark circle{fill:var(--ink)!important}
.mv-chip{border-radius:999px;background:#F1F1F1;border:1px solid var(--line)}
.mv-chip.mute{background:#FFFFFF;color:var(--soft)}
.mv-find .b.askon a,.st-key-mv-examples button{background:#FFFFFF!important;
  border:1px solid var(--line)!important;color:var(--ink)!important}
.mv-find .b.askon a:hover,.st-key-mv-examples button:hover{background:#F3F3F3!important}

/* the medicines day card: black, like the emergency card */
.mv-hero{background:#111111!important;box-shadow:var(--sh-lg)!important;border-radius:18px}
.mv-eyebrow{color:#BDBDBD!important;font-family:var(--mono);letter-spacing:.08em}
.mv-hero-l{color:#D4D4D4!important}
.mv-ring-l{fill:#D4D4D4!important}
.mv-hero .mv-chip{background:rgba(255,255,255,.08);color:#FFFFFF;border-color:rgba(255,255,255,.2)}

/* ---- buttons and fields -------------------------------------------------------- */
:is(.stButton,.stDownloadButton)>button,button[kind="primaryFormSubmit"],
button[kind="secondaryFormSubmit"]{border-radius:10px!important;font-weight:600!important;
  border:1px solid #D4D4D4!important;color:var(--ink)!important;background:#FFFFFF!important;
  box-shadow:var(--sh-sm)!important}
:is(.stButton,.stDownloadButton)>button:hover,button[kind="secondaryFormSubmit"]:hover{
  background:#F5F5F5!important;border-color:#BDBDBD!important}
:is(.stButton,.stDownloadButton)>button[kind="primary"],button[kind="primaryFormSubmit"]{
  background:var(--ink)!important;color:#FFFFFF!important;border-color:var(--ink)!important}
:is(.stButton,.stDownloadButton)>button[kind="primary"] *,button[kind="primaryFormSubmit"] *{
  color:#FFFFFF!important}
:is(.stButton,.stDownloadButton)>button[kind="primary"]:hover,button[kind="primaryFormSubmit"]:hover{
  background:#2A2A2A!important}
div[data-baseweb="input"],div[data-baseweb="select"]>div,div[data-baseweb="textarea"],
[data-testid="stTextInputRootElement"],[data-testid="stTextAreaRootElement"]{
  border-radius:10px!important;border:1px solid #CFCFCF!important;background:#FFFFFF}
:focus-visible{outline:2px solid #111111!important;outline-offset:2px}
div[data-testid="stAlert"]{border-radius:12px;border-width:1px}
/* an info note is ink on white; warnings and errors keep their colour, they are signals */
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]){background:#FFFFFF!important;
  border:1px solid var(--line);border-left:4px solid var(--ink);border-radius:12px}
[data-testid="stAlertContentInfo"],[data-testid="stAlertContentInfo"] *{color:var(--ink)!important}

/* ---- navigation: ui.CSS's white rail and bar, chosen tab in ink ---------------- */
[role="tablist"] [role="tab"][aria-selected="true"] p{color:var(--ink)!important;font-weight:700!important}
@media (min-width: 900px){
  [role="tablist"]::before{background:var(--ink)!important}
  [role="tablist"]::after{font-family:var(--logo)!important;font-weight:400!important;
    letter-spacing:0!important;font-size:20px!important}
}
</style>
""".replace("__FONTS__", FONTS)
