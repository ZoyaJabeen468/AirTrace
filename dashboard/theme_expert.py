"""The experts' pages in the dark look: only their own blocks (classes start with ex-, keys with
ex_). Colours, frame, menu, titles and key figures come from theme_today.py, loaded before."""

CSS_EXPERT = """
<style>
/* ---------- what the page is for ---------- */
.ex-intro {padding: 20px var(--pad) 22px; border-bottom: 1px solid var(--line);}
.stApp .ex-intro p {margin: 0; max-width: 92ch; font-size: 16px; line-height: 1.55;
  color: var(--ink-2); text-wrap: pretty;}
.stApp .ex-intro p + p {margin-top: 6px; font-size: 15px; color: var(--ink-3);}
.ex-intro b {color: var(--ink-2); font-weight: 600;}
[data-testid="stMarkdownContainer"]:has(> [class^="ex-"]) {margin-bottom: 0;}

/* ---------- choices: joined buttons, the chosen one light ---------- */
.stApp .st-key-ex_strip {background: var(--surface); border-bottom: 1px solid var(--line);
  padding: 14px var(--pad); gap: 12px 24px; align-items: center;}
.stApp [class*="st-key-ex_"] [data-testid="stRadio"] [role="radiogroup"] {gap: 0;
  flex-wrap: nowrap; width: fit-content; border: 1px solid var(--edge);}
.stApp [class*="st-key-ex_"] [data-testid="stRadio"] label:has(input) {display: flex; margin: 0;
  padding: 0 17px; height: 44px; align-items: center; cursor: pointer;
  transition: background-color .15s;}
[class*="st-key-ex_"] [data-testid="stRadio"] label:has(input) + label {
  border-inline-start: 1px solid var(--edge);}
[class*="st-key-ex_"] [data-testid="stRadio"] label > div > div:first-child:not(:only-child) {
  display: none;}
.stApp [class*="st-key-ex_"] [data-testid="stRadio"] label > div {margin: 0; padding: 0; gap: 0;
  align-items: center;}
[class*="st-key-ex_"] [data-testid="stRadio"] label:has(input) p {font-size: 15px;
  font-weight: 600; color: var(--ink-2); white-space: nowrap;}
[class*="st-key-ex_"] [data-testid="stRadio"] label:has(input):hover {background: var(--sunk);}
[class*="st-key-ex_"] [data-testid="stRadio"] label:has(input:checked) {background: var(--ink);}
.stApp [class*="st-key-ex_"] [data-testid="stRadio"] label:has(input:checked) p {
  color: var(--ground);}
[class*="st-key-ex_"] [data-testid="stRadio"] label:has(input:focus-visible) {
  outline: 2px solid var(--teal); outline-offset: 2px;}
.stApp p.ex-said {margin: 0; font-size: 16px; line-height: 1.5; color: var(--ink-2);}
[class*="st-key-ex_"] [data-testid="stSelectbox"] [data-testid="stWidgetLabel"] p {
  font-size: 15px; color: var(--ink-2);}
[class*="st-key-ex_"] [data-testid="stSelectbox"]
  :is([role="group"], [data-baseweb="select"] > div) {background: var(--sunk) !important;
  border: 1px solid var(--edge) !important; border-radius: 4px; min-height: 44px;}
[class*="st-key-ex_"] [data-testid="stSelectbox"] :is(input, [data-baseweb="select"] div) {
  font-size: 16px; color: var(--ink) !important; -webkit-text-fill-color: var(--ink);
  cursor: pointer;}
[class*="st-key-ex_"] [data-testid="stSelectbox"] svg {color: var(--teal); fill: currentColor;}
[class*="st-key-ex_"] [data-testid="stSelectbox"] {max-width: 420px;}

/* ---------- key figures ---------- */
.stApp .ex-kpi {border-top: 0;}
.st-key-ex_score .ex-kpi > div:first-child {padding-inline-start: 12px;}
.ex-kpi .n {max-width: 34ch;}

/* ---------- bands ---------- */
.stApp :is(.st-key-ex_city, .st-key-ex_quality, .st-key-ex_full, .st-key-ex_cover, .st-key-ex_score,
  .st-key-ex_bias, .st-key-ex_list, .st-key-ex_files) {padding: 50px var(--pad) 54px; gap: 20px;}
.stApp :is(.st-key-ex_two, .st-key-ex_now) {background: var(--surface);
  border-block: 1px solid var(--line); padding: 50px var(--pad) 54px; gap: 20px;}
.stApp .st-key-ex_score {background: var(--surface); border-block: 1px solid var(--line);}
.stApp .st-key-ex_full {border-top: 1px solid var(--line); gap: 12px;}
.st-key-ex_two [data-testid="stHorizontalBlock"] {gap: 44px 72px; flex-wrap: wrap;}
.st-key-ex_two [data-testid="stColumn"]:first-child {flex: 3 1 480px; min-width: min(480px, 100%);}
.st-key-ex_two [data-testid="stColumn"]:last-child {flex: 2 1 300px; min-width: min(300px, 100%);}
.st-key-ex_two [data-testid="stColumn"] > [data-testid="stVerticalBlock"] {gap: 20px;}
.st-key-ex_choose {gap: 16px 24px;}
[class*="st-key-ex_"] [data-testid="stCaptionContainer"] p {font-size: 15px; line-height: 1.55;
  max-width: 110ch;}
.stApp [class*="st-key-ex_"] p.ex-count {margin: 0; font-size: 16px; color: var(--ink-2);}
[class*="st-key-ex_"] [data-testid="stMarkdownContainer"] > p {font-size: 16px; line-height: 1.55;
  color: var(--ink-2);}
[class*="st-key-ex_"] [data-testid="stMarkdownContainer"] > p strong {color: var(--ink);}

/* warnings: the sand of the site, with the sign and first words carrying it */
.stApp :is([class*="st-key-ex_"]) [data-testid="stAlertContainer"] {
  background: var(--caution-ground); border: 0; border-inline-start: 2px solid var(--caution);
  border-radius: 0; padding: 12px 18px;}
:is([class*="st-key-ex_"]) [data-testid="stAlertContainer"] p {color: var(--ink-2);
  font-size: 16px; line-height: 1.55;}
:is([class*="st-key-ex_"]) [data-testid="stAlertContainer"]
  :is(strong, [data-testid="stIconMaterial"], [data-testid="stAlertDynamicIcon"]) {
  color: var(--caution);}
.stApp .st-key-ex_warn {padding: 0; gap: 0;}
.stApp .st-key-ex_warn [data-testid="stAlertContainer"] {border: 0;
  border-bottom: 1px solid var(--line); padding: 16px var(--pad);}

/* ---------- marks ---------- */
.ex-mk {flex: none; display: inline-block; box-sizing: border-box; width: 14px; height: 14px;
  border-radius: 50%; border: 2.4px solid var(--ink-2); background: transparent;}
.ex-mk.b {border-color: var(--teal); background: var(--teal);}
.ex-mk.w {border-color: var(--caution);}
.ex-mk.f {border: 2px dashed var(--ink-3);}
.ex-res {display: inline-flex; align-items: center; gap: 10px; font-weight: 600;
  color: var(--ink);}
.ex-res:has(.u, .f) {color: var(--ink-2);} .ex-res:has(.w) {color: var(--caution);}
.ex-tag {display: inline-block; padding: 5px 14px; border: 1px dashed var(--ink-3);
  font-size: 16px; font-weight: 600; color: var(--ink);}

/* ---------- groups and tables ---------- */
.ex-grp {display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 12px;
  padding: 24px 12px 6px;}
.ex-grp:first-child {padding-top: 6px;}
.stApp .ex-grp h3, .stApp .ex-grp h3 span {margin: 0; font: 600 21px/1.3 var(--cond);
  color: var(--ink);}
.ex-grp h3 i {margin-inline-end: 10px; vertical-align: -1px;}
.ex-grp h3 [data-testid="stHeaderActionElements"] {display: none;}
.ex-grp b {font-size: 16px; font-weight: 400; color: var(--ink-2);}
.ex-grp > span {font-size: 15px; color: var(--ink-2);}
.ex-scroll {overflow-x: auto;}
.stApp .ex-t {width: 100%; border-collapse: collapse; margin: 0; font-size: 16px;
  color: var(--ink-2); border: 0;}
.stApp .ex-t :is(th, td) {border: 0; border-bottom: 1px solid var(--line); padding: 10px 12px;
  text-align: start; line-height: 1.45; background: transparent;
  font-variant-numeric: tabular-nums;}
.stApp .ex-t tr {border: 0; background: transparent;}
.stApp .ex-t thead th {font-size: 15px; font-weight: 400; color: var(--ink-2);
  border-bottom-color: var(--edge); vertical-align: bottom;}
.stApp .ex-t tbody th {font-weight: 600; color: var(--ink);}
.stApp .ex-t :is(th, td):is(.n, .big) {text-align: end; white-space: nowrap;}
.stApp .ex-t thead th:is(.n, .big) {white-space: normal; overflow-wrap: normal;
  word-break: normal;}
.stApp .ex-t td.big {font: 600 21px/1.2 var(--cond); color: var(--ink);}
.stApp .ex-t td.on {color: var(--ink);}
.stApp .ex-t tbody tr:hover {background: var(--sunk);}
.ex-t small {display: block; font-size: 14px; font-weight: 400; color: var(--caution);}
.ex-t a {font-weight: 600; display: inline-block; padding: 6px 0;}
.ex-t .td-lv {font-weight: 400; color: var(--ink-2);}
/* fixed widths: the columns of one group stand exactly under those of the next */
@media (min-width: 768px) {
  .ex-t:is(.ex-city, .ex-now, .ex-cover, .ex-quality) {table-layout: fixed;}
  .ex-city th:nth-child(1) {width: 17%;} .ex-city th:nth-child(2) {width: 11%;}
  .ex-city th:nth-child(3) {width: 30%;} .ex-city th:nth-child(4) {width: 15%;}
  .ex-city td:nth-child(3), .ex-city th:nth-child(3) {padding-inline: 30px !important;}
  .ex-now th:nth-child(1) {width: 22%;} .ex-now th:nth-child(2) {width: 14%;}
  .ex-now th:nth-child(3) {width: 30%;}
  .ex-now :is(td, th):nth-child(3) {padding-inline-start: 30px;}
  .ex-cover th:nth-child(1) {width: 16%;} .ex-cover th:nth-child(2) {width: 12%;}
  .ex-cover th:nth-child(3) {width: 15%;} .ex-cover th:nth-child(7) {width: 20%;}
  .ex-quality th:nth-child(1) {width: 23%;} .ex-quality th:nth-child(3) {width: 15%;}
  .ex-quality th:nth-child(5) {width: 9.5%;} .ex-quality th:nth-child(6) {width: 7%;}
  .ex-quality th:nth-child(8) {width: 19%;}
  .ex-quality :is(td, th):nth-child(8) {padding-inline-start: 24px;}
  .ex-model tbody th {min-width: 11.5em;}
}

/* ---------- drawings inside a table ---------- */
.ex-plot, .ex-ticks {position: relative; display: block; direction: ltr; min-width: 200px;}
.ex-plot {height: 24px;}
.ex-plot > * {position: absolute;}
.ex-plot s {top: -10px; bottom: -10px; border-left: 1px solid var(--ink-3); opacity: .75;}
.ex-plot u {top: 10.5px; height: 3px; background: var(--ink-2);}
.ex-plot.b u {background: var(--teal);} .ex-plot.w u {background: var(--caution);}
.ex-plot i {top: 5px; margin-left: -7px; background: var(--ground);}
.ex-plot i.b {background: var(--teal);}
.ex-plot em {top: 6px; height: 12px;}
.ex-plot em.lo {background: var(--bar);} .ex-plot em.hi {background: #b3a3d6;}
.ex-ticks {height: 20px;}
.ex-ticks i {position: absolute; transform: translateX(-50%); font-style: normal; font-size: 14px;
  color: var(--ink-3); white-space: nowrap;}
.ex-bar {display: block; min-width: 90px; height: 10px; background: var(--navy-2);
  direction: ltr;}
.ex-bar i {display: block; height: 100%; background: var(--bar);}
.ex-bar.b i {background: var(--teal);} .ex-bar.p i {background: var(--ink-3);}
.ex-num {display: grid; grid-template-columns: 3.4em minmax(70px, 1fr); align-items: center;
  gap: 12px;}
.ex-num b {font: 600 20px/1.2 var(--cond); color: var(--ink); text-align: end;}
.ex-swatch {display: inline-block; width: 22px; height: 10px; background: var(--bar);}
.ex-swatch.hi {background: #b3a3d6;}

/* ---------- real forecasts so far ---------- */
.ex-three {margin: 0; display: flex; flex-wrap: wrap; gap: 16px 34px;}
.ex-three dt {font-size: 15px; font-weight: 400; color: var(--ink-2);}
.ex-three dd {margin: 6px 0 0; font: 600 30px/1.1 var(--cond); color: var(--ink);}
.stApp h3.ex-since {margin: 30px 0 12px; padding: 22px 0 0; border-top: 1px solid var(--line);
  font: 600 19px/1.4 var(--cond); color: var(--ink);}
/* too few real forecasts: a quiet band, and how far they are from the limit */
.ex-need {display: flex; flex-wrap: wrap; align-items: center; gap: 18px 56px;
  padding: 20px var(--pad); background: var(--ground); border-bottom: 1px solid var(--line);}
.ex-need > div {flex: 1 1 420px;}
.stApp .ex-need h3 {margin: 0; padding: 0; font: 600 20px/1.4 var(--cond); color: var(--caution);}
.stApp .ex-need p {margin: 6px 0 0; max-width: 76ch; font-size: 16px; line-height: 1.55;
  color: var(--ink-2);}
.ex-need dl {margin: 0; display: flex; flex-wrap: wrap; gap: 16px 40px;}
.ex-need dl > div {width: 210px;}
.ex-need dt {font-size: 15px; font-weight: 400; color: var(--ink-2);}
.ex-need dd {margin: 4px 0 8px; font: 600 28px/1.2 var(--cond); color: var(--ink);}
.ex-need dd small {margin-inline-start: 10px; font: 400 15px 'IBM Plex Sans', sans-serif;
  color: var(--ink-2);}

/* ---------- the full tables ---------- */
.stApp [class*="st-key-ex_t_"] {gap: 10px; padding: 22px 0 0;}
.stApp .st-key-ex_full .aq-sub {margin: 0; font-size: 16px; line-height: 1.5; color: var(--ink-2);
  max-width: 100ch;}
.st-key-ex_full [data-testid="stHeading"] {padding: 0; margin: 0;}
.stApp .st-key-ex_full [data-testid="stElementContainer"]:has(.aq-sub),
.stApp .st-key-ex_full [data-testid="stHeading"] [data-testid="stMarkdownContainer"],
.stApp .st-key-ex_full [data-testid="stMarkdownContainer"]:has(> .aq-sub) {margin-block: 0;}
.st-key-ex_full [data-testid="stHeading"] :is(h3, h3 *) {font: 600 20px/1.35 var(--cond);
  color: var(--ink);}
.st-key-ex_full [data-testid="stTabs"] button p {color: var(--ink-2);}
.st-key-ex_full [data-testid="stTabs"] button[aria-selected="true"] p {color: var(--teal);}
[class*="st-key-ex_"] [data-testid="stDataFrame"] {border: 0;}

/* ---------- test alerts: two columns of messages, a line above each, no boxes ---------- */
.ex-msgs {display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 56px;}
.ex-msgs article {border-top: 1px solid var(--line); padding: 20px 0 24px;}
.ex-msgs .top {display: flex; flex-wrap: wrap; align-items: center; gap: 6px 16px;}
.ex-msgs h3 {margin: 0; font: 600 20px/1.35 var(--cond); color: var(--ink);}
.ex-msgs h3 [data-testid="stHeaderActionElements"] {display: none;}
.ex-msgs .sim {padding: 2px 10px; border: 1px dashed var(--caution); color: var(--caution);
  font-size: 15px;}
.stApp .ex-msgs p.when {margin: 4px 0 0; font-size: 15px; color: var(--ink-3);}
.ex-msgs .aq-msg {margin-top: 10px; font-size: 16px; line-height: 1.55; color: var(--ink-2);
  max-width: 68ch;}
.stApp .st-key-ex_list [data-testid="stCheckbox"]
  label:has(input:not(:checked)) > div:nth-child(2) {
  background: var(--sunk); box-shadow: 0 0 0 1.5px var(--ink-3);}
.st-key-ex_list [data-testid="stCheckbox"] p {font-size: 16px; color: var(--ink);}

/* ---------- smaller screens ---------- */
@media (max-width: 1180px) {
  .stApp .ex-t :is(th, td) {padding-inline: 8px;}
  .ex-plot, .ex-ticks {min-width: 170px;}
  .ex-grp {padding-inline: 8px;}
}
@media (min-width: 768px) and (max-width: 1180px) {
  .stApp .ex-t thead th {font-size: 14px;}
  .ex-city th:nth-child(1) {width: 16%;} .ex-city th:nth-child(2) {width: 11%;}
  .ex-city th:nth-child(3) {width: 25%;} .ex-city th:nth-child(4) {width: 16%;}
  .ex-city :is(td, th):nth-child(3) {padding-inline: 20px !important;}
  .ex-quality th:nth-child(1) {width: 20%;} .ex-quality th:nth-child(8) {width: 17%;}
  .ex-quality :is(td, th):nth-child(8) {padding-inline-start: 14px;}
}
@media (max-width: 767px) {
  .stApp :is(.st-key-ex_city, .st-key-ex_quality, .st-key-ex_full, .st-key-ex_cover,
    .st-key-ex_score, .st-key-ex_bias, .st-key-ex_list, .st-key-ex_files, .st-key-ex_two,
    .st-key-ex_now) {padding-block: 36px 40px; gap: 18px;}
  .stApp .st-key-ex_strip {flex-direction: column; align-items: stretch;}
  .st-key-ex_strip > * {width: 100% !important; flex: none !important;}
  .stApp [class*="st-key-ex_"] :is([data-testid="stRadio"],
    [data-testid="stElementContainer"]:has([data-testid="stRadio"])) {width: 100% !important;}
  .stApp [class*="st-key-ex_"] [data-testid="stRadio"] [role="radiogroup"] {width: 100%;}
  .stApp [class*="st-key-ex_"] [data-testid="stRadio"] label:has(input) {flex: 1 1 0;
    padding: 4px 8px; height: auto; min-height: 46px; justify-content: center;}
  .stApp [class*="st-key-ex_"] [data-testid="stRadio"] [role="radiogroup"] > * {flex: 1 1 0;}
  [class*="st-key-ex_"] [data-testid="stRadio"] label:has(input) p {white-space: normal;
    text-align: center; line-height: 1.3;}
  [class*="st-key-ex_"] [data-testid="stSelectbox"] {max-width: none;}
  .ex-msgs {grid-template-columns: minmax(0, 1fr);}
  /* a row becomes a block: its name and main number, the drawing, then named values */
  .ex-grp {padding: 20px 0 4px;}
  .stApp .ex-t, .ex-t :is(tbody, thead) {display: block;}
  .stApp .ex-t tr {display: grid; grid-template-columns: minmax(0, 3fr) minmax(0, 2fr);
    gap: 5px 16px; align-items: baseline; padding: 14px 0; border-bottom: 1px solid var(--line);}
  .stApp .ex-t :is(th, td) {display: block; border: 0; padding: 0; min-width: 0;}
  .stApp .ex-t tbody td {font-size: 15px;}
  .ex-plot s {top: 0; bottom: 0;}
  .stApp .ex-t:is(.ex-city, .ex-bias) .plot {padding-inline: 16px;}
  .stApp .ex-t thead th:not(.plot) {display: none;}
  .stApp .ex-t thead tr {padding: 6px 0 2px; border-color: var(--edge);}
  .stApp .ex-t thead:not(:has(.plot)) {display: none;}
  .stApp .ex-t .plot, .stApp .ex-t .wide {grid-column: 1 / -1;}
  .stApp .ex-t tbody th {font-size: 18px;}
  .stApp .ex-t tr:not(:has(.big)) th {grid-column: 1 / -1;}
  .stApp .ex-t td.big {grid-area: 1 / 2; font-size: 25px;}
  .stApp .ex-t td.n {text-align: start; white-space: normal; color: var(--ink);}
  .stApp .ex-t td[data-k]::before {content: attr(data-k) ": "; color: var(--ink-3);
    font-size: 14px;}
  .stApp .ex-t td.quiet::before {content: none;}
  .ex-t .ex-bar {min-width: 0;}
  .stApp .ex-t td:empty {display: none;}
}
</style>
"""

# Urdu: right to left, and lines tall enough for Nastaliq
CSS_EXPERT_UR = """
<style>
.stApp :is(.ex-intro p, .ex-said, .ex-count, .ex-grp h3, .ex-grp h3 span, .ex-grp b, .ex-grp span,
  .ex-t th, .ex-t td, .ex-t small, .ex-res, .ex-tag, .ex-three dt, .ex-msgs h3, .ex-msgs p,
  .ex-msgs .sim, .ex-need p, .ex-need dt, .ex-need dd small),
.stApp [class*="st-key-ex_"] :is([data-testid="stRadio"], [data-testid="stSelectbox"]) p,
.stApp [class*="st-key-ex_"] [data-testid="stSelectbox"] :is(input, [data-baseweb="select"] div) {
  font-family: 'IBM Plex Sans', 'Noto Nastaliq Urdu', sans-serif;
}
.ex-intro, .stApp [class*="st-key-ex_"], .td-kpi {direction: rtl;}
.stApp .ex-t td.big, .ex-num b, .ex-three dd, .stApp .ex-need :is(h3, dd),
.stApp h3.ex-since {font-family: 'IBM Plex Sans Condensed',
  'Noto Nastaliq Urdu', sans-serif;}
.stApp .ex-intro p, .stApp p.ex-said, .stApp .ex-need p, .stApp [class*="st-key-ex_"] p.ex-count,
[class*="st-key-ex_"] [data-testid="stMarkdownContainer"] > p,
[class*="st-key-ex_"] [data-testid="stCaptionContainer"] p,
:is([class*="st-key-ex_"]) [data-testid="stAlertContainer"] p,
.ex-msgs .aq-msg, .stApp .ex-msgs p.when {line-height: 2.1;}
.stApp .ex-t :is(th, td), .ex-grp > :is(b, span), .ex-three dt, .ex-t small,
.ex-need dt, .stApp .ex-need h3, .stApp h3.ex-since {line-height: 2;}
.stApp .ex-t :is(th, td) {padding-block: 5px;}
.stApp .ex-grp h3, .stApp .ex-grp h3 span, .ex-msgs h3 {font-size: 19px; line-height: 2;}
.ex-tag, .ex-msgs .sim {line-height: 2; padding-block: 0;}
.st-key-ex_full [data-testid="stHeading"] :is(h3, h3 *) {line-height: 2;
  font-family: 'IBM Plex Sans Condensed', 'Noto Nastaliq Urdu', sans-serif;}
.stApp .st-key-ex_full .aq-sub {line-height: 2.1;}
@media (max-width: 767px) {
  .stApp .ex-t :is(th, td) {padding: 0;}
  .stApp .ex-t tr {gap: 0 18px;}
}
</style>
"""
