"""The look of the site: one style sheet, built from the design tokens in style.py.

Class names start with aq-. Building blocks that use them are in components.py, so a page
never writes its own styling. Spacing is in steps of 4 px; corners are 6 px everywhere."""

from __future__ import annotations

from style import TOKENS

_VARS = "".join(f"--{name}:{value};" for name, value in TOKENS.items())

CSS = (
    "<style>:root{"
    + _VARS
    + "--radius:6px;}</style>"
    + """
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Nastaliq+Urdu:wght@400;600&display=swap');

/* ---------- page frame ---------- */
[data-testid="stApp"], [data-testid="stAppViewContainer"] {background: var(--ground);}
[data-testid="stMainBlockContainer"] {max-width: 1240px; padding: 4.75rem 1.5rem 2.5rem;}
[data-testid="stElementContainer"]:has([data-testid="stMarkdownContainer"] > style) {
  display: none;
}
/* our own blocks keep the normal distance to what follows (Streamlit pulls text up) */
[data-testid="stMarkdownContainer"]:has(> [class^="aq-"]) {margin-bottom: 0;}
[data-testid="stMarkdownContainer"]:has(> .aq-sub) {margin-bottom: -.5rem;}
/* the language switch and (on wide screens) the phone menu take no room in the page */
[data-testid="stLayoutWrapper"]:has(> .st-key-lang_switch) {position: absolute;}
[data-testid="stLayoutWrapper"]:has(> .st-key-mobile_nav) {display: none;}
h1, h2, h3, h4 {color: var(--ink); letter-spacing: -.005em;}
[data-testid="stHeading"] h3 {padding: 1.25rem 0 .5rem;}
[data-testid="stElementContainer"]:has(.aq-sub) {margin-top: -.55rem;}
:is([data-testid="stSelectbox"], [data-testid="stMultiSelect"], [data-testid="stTextInput"])
  [role="group"], [data-testid="stTextInput"] input {background: var(--surface);}
[data-testid="stCaptionContainer"] {opacity: 1; color: var(--ink-2);}
[data-testid="stCaptionContainer"] p {color: var(--ink-2); max-width: 90ch;}

/* ---------- header and navigation ---------- */
[data-testid="stHeader"] {background: var(--navy); height: 3.75rem;}
[data-testid="stHeader"] [data-testid="stToolbar"] {color: #fff;}
[data-testid="stHeader"] button, [data-testid="stHeader"] button svg,
[data-testid="stHeader"] button p {color: #dbe5ee; fill: currentColor;}
[data-testid="stExpandSidebarButton"] span {color: #fff !important;}
/* the menu panel on phones: same navy top as the header, with a visible close button */
[data-testid="stSidebarHeader"] {background: var(--navy); margin: 0 -20px 16px; padding: 0 20px;}
[data-testid="stSidebarCollapseButton"] {
  display: inline-flex !important; visibility: visible !important;
}
[data-testid="stSidebarCollapseButton"] span {color: #fff !important;}
[data-testid="stHeaderLogo"], [data-testid="stLogo"] {height: 1.9rem;}
[data-testid="stTopNavLink"] {color: #dbe5ee; border-radius: 4px; background: transparent;}
[data-testid="stTopNavLink"] p, [data-testid="stTopNavLink"] span {color: #dbe5ee;}
[data-testid="stTopNavLink"]:hover, [data-testid="stTopNavSection"]:hover {
  background: var(--navy-2) !important;
}
[data-testid="stTopNavLink"][aria-current="page"] {
  background: transparent; box-shadow: inset 0 -3px 0 var(--emerald); border-radius: 0;
}
[data-testid="stTopNavLink"][aria-current="page"] :is(p, span) {color: #fff; font-weight: 600;}
/* inside the drop-down list the background is white */
[data-testid="stTopNavPopover"] [data-testid="stTopNavLink"] :is(p, span),
[data-testid="stTopNavDropdownLink"] :is(p, span) {color: var(--ink);}

/* language switch: sits in the header, right */
.st-key-lang_switch {
  position: fixed; top: .85rem; inset-inline-end: auto; right: 4rem; left: auto;
  z-index: 999990; /* same layer as the header, under the phone menu panel */
  width: auto !important; direction: ltr;
}
.st-key-lang_switch [role="radiogroup"] {
  gap: 0; flex-wrap: nowrap; border: 1px solid #44607c; border-radius: 4px; overflow: hidden;
}
.st-key-lang_switch [role="radiogroup"] label {
  margin: 0; padding: 0 .7rem; height: 1.9rem; align-items: center; cursor: pointer;
}
.st-key-lang_switch [role="radiogroup"] label > div > div:first-child {display: none;}
.st-key-lang_switch [role="radiogroup"] label > div {margin: 0; padding: 0; gap: 0;}
[data-testid="stTopNav"] {margin-right: 8.5rem;}
[data-testid="stTopNav"] [data-testid="stTopNavLink"] > span:first-child {display: none;}
.st-key-lang_switch [role="radiogroup"] label p {
  color: #dbe5ee; font-size: .85rem; line-height: 1.9rem !important; white-space: nowrap;
}
.st-key-lang_switch label:has(input:checked) {background: #ffffff;}
.st-key-lang_switch label:has(input:checked) p {color: var(--navy) !important; font-weight: 600;}
.st-key-lang_switch label:has(input:focus-visible) {outline: 2px solid var(--emerald);}

/* phone menu: hidden on wide screens, a swipeable row under the header on phones */
.st-key-mobile_nav {display: none;}

/* ---------- page header, status line ---------- */
.aq-status {
  display: flex; flex-wrap: wrap; gap: .25rem 1.25rem; color: var(--ink-2); font-size: .8125rem;
}
.aq-page {padding: .25rem 0 .5rem;}
.aq-page h1 {font-size: 1.75rem; font-weight: 600; line-height: 1.25; margin: 0; padding: 0;}
.aq-page p {color: var(--ink-2); font-size: 1rem; line-height: 1.5; margin: .35rem 0 0;
  max-width: 100ch;}
.aq-page p b {color: var(--ink); font-weight: 600;}
.aq-sub {color: var(--ink-2); font-size: .9375rem; line-height: 1.5; margin: 0 0 .5rem;
  max-width: 100ch;}

/* ---------- alert strip (smog expected) ---------- */
.st-key-smog_strip, .st-key-stale_strip {
  background: #fff6e3; border: 1px solid #ecd08f; border-radius: var(--radius);
  padding: .6rem .9rem; align-items: center; gap: .5rem 1rem;
}
.st-key-smog_strip [data-testid="stMarkdownContainer"],
.st-key-stale_strip [data-testid="stMarkdownContainer"] {margin-bottom: 0;}
.st-key-smog_strip {flex-wrap: nowrap;}
.st-key-smog_strip p, .st-key-stale_strip p {color: #4d3300; font-size: .9375rem;
  line-height: 1.5; margin: 0;}
.st-key-smog_strip a {
  background: #fff; border: 1px solid #d9b765; border-radius: 4px; padding: .2rem .65rem;
}
.st-key-smog_strip a p {font-weight: 600; font-size: .875rem; white-space: nowrap;}
.st-key-smog_strip a span[data-testid="stIconMaterial"] {color: #6b4700;}

/* ---------- national panel (overview) ---------- */
.aq-nation {
  background: var(--navy); color: #fff; border-radius: var(--radius); padding: 1.5rem 1.75rem;
  display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 6fr); gap: 1.5rem 2.5rem;
  align-items: center;
}
.aq-nation .aq-when {color: #a9bccd; font-size: .875rem; margin: 0 0 .35rem;}
.aq-nation h2 {color: #fff; font-size: 1.75rem; line-height: 1.25; font-weight: 600; margin: 0;
  padding: 0;}
.aq-nation .aq-cover {color: #cfdbe6; font-size: .9375rem; line-height: 1.5; margin: .6rem 0 0;}
.aq-cells {display: flex; gap: 3px; direction: ltr;}
.aq-cells span {flex: 1 1 0; height: 2.6rem; border-radius: 2px;}
.aq-cells .aq-est {background-image: repeating-linear-gradient(135deg,
  rgba(255,255,255,.6) 0 2px, transparent 2px 7px);}
.aq-counts {display: flex; flex-wrap: wrap; gap: .3rem 1.1rem; margin-top: .75rem;
  font-size: .875rem; color: #dbe5ee;}
.aq-counts b {color: #fff; font-weight: 600;}
.aq-dot {
  display: inline-block; width: .7rem; height: .7rem; border-radius: 2px; flex: none;
  margin-inline-end: .4rem; vertical-align: -.05rem;
}
.aq-nation .aq-dot {box-shadow: 0 0 0 1px rgba(255,255,255,.35);}

/* ---------- number tiles ---------- */
.aq-stats {display: grid; grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr));
  background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius);
  overflow: hidden;}
.aq-stats > div {padding: .9rem 1.1rem; border-inline-start: 1px solid var(--line);
  margin-inline-start: -1px;}
.aq-stats .k {color: var(--ink-2); font-size: .8125rem; line-height: 1.35;}
.aq-stats .v {color: var(--ink); font-size: 1.5rem; font-weight: 600; line-height: 1.3;
  font-variant-numeric: tabular-nums;}
.aq-stats .n {color: var(--ink-2); font-size: .8125rem; line-height: 1.4;}

/* ---------- labels: air level, kind of number ---------- */
.aq-badge {
  display: inline-block; padding: .05rem .55rem; border-radius: 4px; font-weight: 600;
  font-size: .8125rem; line-height: 1.55; white-space: nowrap;
}
.aq-badge-big {font-size: 1rem; padding: .15rem .75rem;}
/* solid = measured by sensors, dashed outline = computer estimate, teal = our prediction */
.aq-prov {
  display: inline-block; padding: 0 .55rem; border-radius: 4px; font-size: .8125rem;
  font-weight: 600; line-height: 1.6; white-space: nowrap; border: 1px solid var(--ink);
}
.aq-prov-sensor {background: var(--ink); color: #fff;}
.aq-prov-mixed {background: var(--sunk); color: var(--ink); border-color: #9fb0c1;}
.aq-prov-estimated {background: #fff; color: var(--ink); border: 1px dashed var(--ink-2);}
.aq-prov-unavailable {background: #fff; color: var(--ink-2); border-color: #b7c2ce;}
.aq-prov-forecast {background: var(--teal-tint); color: #075e58; border-color: #9ccfc8;}

/* ---------- cards ---------- */
.aq-card {
  background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius);
  padding: 1rem 1.15rem; margin-bottom: .25rem; color: var(--ink);
}
.aq-card h3 {margin: 0 0 .35rem; padding: 0; font-size: 1.0625rem; font-weight: 600;}
.aq-big {font-size: 3.25rem; font-weight: 600; line-height: 1.05;
  font-variant-numeric: tabular-nums;}
.aq-unit {font-size: 1rem; color: var(--ink-2); font-weight: 400;}
.aq-muted {color: var(--ink-2); font-size: .875rem; line-height: 1.5;}
.aq-card p.aq-muted {font-size: .875rem; margin: .6rem 0 0;}
.aq-tags {display: flex; flex-wrap: wrap; gap: .4rem; align-items: center; margin: .5rem 0;}
.aq-do {border-top: 1px solid var(--line); margin-top: .9rem; padding-top: .75rem;
  font-size: .9375rem; line-height: 1.5;}
.aq-msg {white-space: pre-wrap; font-size: .9375rem; margin-top: .5rem;}
.aq-note {
  background: var(--sunk); border-radius: var(--radius); padding: .5rem .9rem;
  color: var(--ink-2); font-size: .9375rem; margin: 0 0 .75rem;
}
.aq-note p {margin: 0;}
.aq-list {margin: .25rem 0 .4rem; padding-inline-start: 1.2rem;}
.aq-list li {margin: .2rem 0; font-size: .9375rem;}

/* facts: name on one side, value on the other */
.aq-facts {display: grid; gap: 0; margin: 0;}
.aq-facts > div {display: flex; justify-content: space-between; gap: 1rem; padding: .5rem 0;
  border-top: 1px solid var(--line); font-size: .9375rem; line-height: 1.45;}
.aq-facts > div:first-child {border-top: 0; padding-top: .1rem;}
.aq-facts span:first-child {color: var(--ink-2);}
.aq-facts span:last-child {font-weight: 600; text-align: end;}

/* ---------- air level scale and legend ---------- */
.aq-scale {direction: ltr; margin: .85rem 0 .1rem; max-width: 34rem;}
.aq-scale .bar {display: flex; gap: 2px; position: relative;}
.aq-scale .bar i {flex: 1 1 0; height: .5rem;}
.aq-scale .bar i:first-child {border-radius: 3px 0 0 3px;}
.aq-scale .bar i:nth-child(6) {border-radius: 0 3px 3px 0;}
.aq-scale .mark {position: absolute; top: -.3rem; width: 4px; height: 1.1rem; margin-left: -2px;
  background: var(--ink); border-radius: 2px; box-shadow: 0 0 0 2px #fff;}
.aq-scale .ends {display: flex; gap: 2px; color: var(--ink-2); font-size: .75rem;
  font-variant-numeric: tabular-nums; margin-top: .25rem;}
.aq-scale .ends span {flex: 1 1 0;}
.aq-legend {display: flex; flex-wrap: wrap; gap: .3rem 1.1rem; color: var(--ink-2);
  font-size: .8125rem; line-height: 1.5; margin: .1rem 0;}
.aq-legend .rng {font-variant-numeric: tabular-nums; margin-inline-start: .3rem;}
.aq-key {display: inline-block; width: .8rem; height: .8rem; border-radius: 50%;
  margin-inline-end: .4rem; vertical-align: -.1rem; border: 2px solid #52637a;
  background: #52637a;}
.aq-key.mixed {opacity: .5;}
.aq-key.est {background: transparent;}

/* ---------- city rows (ranking, outlook) ---------- */
[class*="st-key-row_"] {position: relative; border-bottom: 1px solid var(--line);}
[class*="st-key-row_"]:hover {background: var(--sunk);}
/* the button covers the whole row, so the row itself is the link (keyboard too) */
[class*="st-key-row_"] [data-testid="stElementContainer"]:has([data-testid="stButton"]) {
  position: absolute; inset: 0; width: 100% !important; height: 100%;
}
[class*="st-key-row_"] [data-testid="stButton"] {height: 100%; width: 100%;}
[class*="st-key-row_"] [data-testid="stButton"] button {
  width: 100%; height: 100%; min-height: 0; background: transparent !important; border: 0;
  box-shadow: none;
}
[class*="st-key-row_"] [data-testid="stButton"] button p {opacity: 0;}
[class*="st-key-row_"] [data-testid="stButton"] button:focus-visible {
  outline: 2px solid var(--teal); outline-offset: -2px;
}
.aq-row {display: grid; grid-template-columns: 1.6rem minmax(0, 1fr) auto 3.2rem;
  gap: .15rem .7rem; align-items: center; padding: .5rem .75rem;}
.aq-row .no {color: var(--ink-2); font-size: .8125rem; font-variant-numeric: tabular-nums;}
.aq-row .who b {font-weight: 600; font-size: .9375rem;}
.aq-row .who div {color: var(--ink-2); font-size: .8125rem; line-height: 1.4;}
.aq-row .pm {font-size: 1.25rem; font-weight: 600; text-align: end;
  font-variant-numeric: tabular-nums;}
.st-key-rank_list {background: var(--surface); border-radius: var(--radius); gap: 0;
  padding: 0 .25rem;}
.st-key-rank_list [data-testid="stVerticalBlock"] {gap: 0;}

/* small tables */
.aq-scroll {overflow-x: auto;}
.aq-table {width: 100%; border-collapse: collapse; background: var(--surface);
  border: 1px solid var(--line); border-radius: var(--radius); font-size: .9375rem;}
.aq-table th {text-align: start; color: var(--ink-2); font-weight: 600; font-size: .8125rem;
  background: var(--sunk); padding: .5rem .8rem; border: 0;}
.aq-table td {padding: .5rem .8rem; border: 0; border-top: 1px solid var(--line);
  vertical-align: middle;}
.aq-table .city {white-space: nowrap; font-weight: 600;}
.aq-table .num {font-weight: 600; font-variant-numeric: tabular-nums; display: inline-block;
  min-width: 2.2rem;}

/* ---------- forecast cards: teal, never like a measurement ---------- */
.aq-fc {border-color: #9ccfc8; border-top: 3px solid var(--teal); height: 100%;}
.aq-fc .aq-fc-head {display: flex; justify-content: space-between; align-items: center;
  gap: .5rem; flex-wrap: wrap;}
.aq-fc h3 .aq-date {display: block; font-size: .8125rem; font-weight: 400; color: var(--ink-2);}
.aq-fc .aq-fc-made {font-size: .8125rem; line-height: 1.5; color: var(--ink-2); margin-top: .35rem;}
.aq-fc .aq-fc-main {font-size: .875rem; color: var(--ink-2); margin: .5rem 0 .25rem;}
.aq-fc .aq-fc-main > b {display: block; font-size: 2.1rem; line-height: 1.2; color: var(--ink);
  font-weight: 600; font-variant-numeric: tabular-nums;}
.aq-fc .aq-fc-main > i {display: block; font-style: normal; font-size: 1.0625rem;
  font-weight: 600; color: var(--ink);}
.aq-fc .aq-fc-main > i::first-letter {text-transform: uppercase;}
.aq-fc .aq-fc-other {border-top: 1px solid var(--line); margin-top: .6rem; padding-top: .6rem;
  font-size: .875rem; line-height: 1.6;}
/* a day with only the computer estimate: grey and dashed, not teal */
.aq-fc-cams {border: 1px dashed #9fb0c1; border-top: 3px solid #9fb0c1;}
.aq-meter {direction: ltr; height: .5rem; background: var(--sunk); border-radius: 3px;
  margin: .6rem 0 .8rem;}
.aq-meter i {display: block; height: 100%; border-radius: 3px;}
.aq-range {direction: ltr; display: flex; align-items: center; height: .85rem;
  margin: .4rem 0 .3rem;}
.aq-range i {height: .45rem; background: var(--sunk);}
.aq-range i.in {background: #8fcac2;}
.aq-range u {flex: none; width: 3px; height: .85rem; background: var(--teal);}

/* ---------- lists of cards (health, words, test alerts) ---------- */
.aq-grid {display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem;}
.aq-grid.three {grid-template-columns: repeat(3, minmax(0, 1fr));}
.aq-grid .aq-card {margin: 0;}
.aq-lvl-head {display: flex; justify-content: space-between; align-items: center; gap: .75rem;
  flex-wrap: wrap; margin-bottom: .6rem;}
.aq-term {border-top: 1px solid var(--line); padding: .8rem 0; display: grid; gap: .25rem 2rem;
  grid-template-columns: minmax(0, 1fr) minmax(0, 3fr);}
.aq-term b {font-weight: 600;}
.aq-term span {color: var(--ink-2);}

/* ---------- Streamlit's own parts ---------- */
[data-testid="stAlertContainer"] {border: 1px solid rgba(20,38,59,.12);
  border-radius: var(--radius); padding: .7rem .9rem;}
[data-testid="stVegaLiteChart"], .st-key-fc_block, .aq-panel {
  background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius);
}
[data-testid="stDeckGlJsonChart"] {border: 1px solid var(--line); border-radius: var(--radius);
  overflow: hidden;}
[data-testid="stExpander"] details {background: var(--surface);}
.aq-foot {border-top: 1px solid var(--line); margin-top: 2rem; padding-top: 1rem;}

/* ---------- tablets ---------- */
@media (max-width: 1000px) {
  .aq-nation {grid-template-columns: minmax(0, 1fr); padding: 1.25rem;}
  .aq-row {padding: .6rem .5rem; grid-template-columns: 1.4rem minmax(0, 1fr) 3rem;}
  .aq-row .lvl {grid-column: 2; grid-row: 2;}
  .aq-row .pm {grid-column: 3; grid-row: 1 / 3;}
  .aq-row .no {grid-row: 1 / 3;}
  .aq-fc .aq-prov {white-space: normal;}
}
/* ---------- phones ---------- */
@media (max-width: 767px) {
  [data-testid="stMainBlockContainer"] {padding: 3.9rem .9rem 2rem;}
  [data-testid="stHeader"] {height: 3.25rem;}
  .st-key-lang_switch {top: .65rem; right: .9rem;}
  [data-testid="stMainMenu"] {display: none;}
  .aq-stats > div:last-child:nth-child(odd) {grid-column: 1 / -1;}
  .st-key-smog_strip {flex-wrap: wrap;}
  .aq-page h1, .aq-nation h2 {font-size: 1.4rem;}
  .aq-page p {font-size: .9375rem;}
  .aq-big {font-size: 2.6rem;}
  .aq-stats {grid-template-columns: 1fr 1fr;}
  .aq-grid, .aq-grid.three, .aq-term {grid-template-columns: minmax(0, 1fr);}
  .aq-stats > div {padding: .7rem .8rem; border-top: 1px solid var(--line); margin-top: -1px;}
  .aq-stats .v {font-size: 1.2rem;}
  .aq-cells span {height: 2rem;}
  .aq-table td, .aq-table th {padding: .5rem;}
  .aq-table .aq-badge {display: block; width: fit-content; white-space: normal;
    line-height: 1.3; padding: .15rem .45rem;}
  [data-testid="stLayoutWrapper"]:has(> .st-key-mobile_nav) {display: block;}
  .st-key-mobile_nav {
    display: flex; flex-direction: row; flex-wrap: nowrap; overflow-x: auto; gap: 0;
    margin: 0 -.9rem; padding: 0 .4rem; width: calc(100% + 1.8rem); max-width: none;
    border-bottom: 1px solid var(--line);
    background: var(--surface); scrollbar-width: none; -webkit-overflow-scrolling: touch;
  }
  .st-key-mobile_nav > div {flex: 0 0 auto; width: auto !important;}
  .st-key-mobile_nav a {padding: .65rem .7rem; white-space: nowrap; border-radius: 0;
    background: transparent;}
  .st-key-mobile_nav a[aria-current="page"] {box-shadow: inset 0 -3px 0 var(--teal);}
  .st-key-mobile_nav a > span:first-child {display: none;}
}
@media (prefers-reduced-motion: reduce) {* {transition: none !important;}}
</style>
"""
)

# Urdu: the whole page runs right to left; charts, maps, tables and sliders keep their own
# left-to-right inside. Nastaliq letters are tall, so lines need far more room.
CSS_UR = """
<style>
[data-testid="stMainBlockContainer"],
[data-testid="stMainBlockContainer"] :is([data-testid="stMarkdownContainer"],
  [data-testid="stCaptionContainer"], [data-testid="stWidgetLabel"]) {
  direction: rtl; text-align: right;
}
[data-testid="stVegaLiteChart"], [data-testid="stDeckGlJsonChart"], [data-testid="stDataFrame"],
[data-testid="stSlider"] [data-baseweb="slider"], [data-testid="stSlider"] [role="slider"] {
  direction: ltr;
}
.stApp :is(h1, h2, h3, h4, p, li, label, td, th, summary, .aq-badge, .aq-prov, .aq-msg,
  .aq-muted, .aq-card, .aq-card div, .aq-stats .k, .aq-stats .v, .aq-stats .n, .aq-facts span,
  .aq-row b, .aq-row .who div, .aq-legend, .aq-counts, .aq-status, .aq-do, .aq-note),
[data-testid="stTopNavPopover"] p {
  /* digits and Latin words come from IBM Plex Sans, Urdu letters from Noto Nastaliq */
  font-family: 'IBM Plex Sans', 'Noto Nastaliq Urdu', sans-serif; letter-spacing: 0;
}
[data-testid="stMainBlockContainer"] :is(h1, h2, h3, h4),
[data-testid="stMainBlockContainer"] [data-testid="stHeading"] * {
  direction: rtl; text-align: right;
}
[data-testid="stIconMaterial"] {direction: ltr;}
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
[data-testid="stCaptionContainer"] p, .aq-msg, .aq-page p, .aq-sub, .aq-muted, .aq-do,
.aq-card div, .aq-list li, .aq-nation .aq-cover, .aq-nation .aq-when, .aq-stats .n,
.aq-stats .k, .aq-facts > div, .aq-row .who div, .aq-legend, .aq-counts, .aq-status,
.st-key-smog_strip p, .st-key-stale_strip p {line-height: 2.2;}
.stApp :is(h1, h2, h3, h4), .aq-page h1, .aq-nation h2, .aq-stats .v {line-height: 2.1;}
.aq-page h1, .aq-nation h2 {font-size: 1.55rem;}
.aq-big, .aq-row .pm, .aq-fc .aq-fc-main > b, .aq-table .num {
  font-family: 'IBM Plex Sans', sans-serif !important; line-height: 1.3;
}
.aq-badge, .aq-prov {line-height: 2.1; padding-bottom: .15rem;}
[data-testid="stTopNavLink"] p, [data-testid="stTopNavSection"] p {line-height: 2;}
@media (max-width: 767px) {.aq-page h1, .aq-nation h2 {font-size: 1.25rem;}}
</style>
"""
