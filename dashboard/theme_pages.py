"""The everyday pages in the dark look, after Today and My city: only their own blocks (Health
advice: classes start with hl-; Compare cities: cmp-; Smoke from fires: sm-; Get
alerts: nt-; Words explained: wd-). Colours,
frame, menu, titles and source signs come from theme_today.py, joined period buttons from
theme_city.py, the introduction under the title, lists to choose from and tables from
theme_expert.py; all are loaded before."""

# a warning sign as a drawing, in the sand of the site's warnings (%23 = #)
_SIGN = (
    "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' "
    "fill='none' stroke='%23eddcb4' stroke-width='1.8' stroke-linejoin='round' "
    "stroke-linecap='round'%3E%3Cpath d='M12 3.5L22 20.5H2zM12 10v5M12 17.8v.2'/%3E%3C/svg%3E\")"
)

CSS_PAGES = (
    """
<style>
[data-testid="stMarkdownContainer"]:has(> :is([class^="hl-"], [class^="cmp-"], [class^="sm-"],
  [class^="nt-"], [class^="wd-"], .cmp-t)) {
  margin-bottom: 0;}
.stApp .st-key-hl_levels {padding: 48px var(--pad) 56px; gap: 16px;}
.stApp .st-key-hl_tips {padding: 50px var(--pad) 56px; gap: 24px; background: var(--surface);
  border-block: 1px solid var(--line);}
:is(.hl-steps, .hl-help, .hl-two) [data-testid="stHeaderActionElements"] {display: none;}

/* ---------- the six air levels: one ladder, worst on top, its colour as the rail ---------- */
.stApp .hl-steps {list-style: none; margin: 12px 0 0; padding: 0;
  border-top: 1px solid var(--line);}
.stApp .hl-steps li {text-align: start;}
.stApp .hl-steps > li {margin: 0; padding: 0; display: grid; gap: 0 32px;
  grid-template-columns: 104px minmax(0, 1.05fr) minmax(0, .85fr) minmax(0, 1.5fr);}
.hl-steps > li > div {padding: 24px 0 20px; border-bottom: 1px solid var(--line);}
.stApp .hl-steps .rung {display: flex; flex-direction: column; align-items: center;
  justify-content: center; gap: 4px; padding: 20px 6px; border: 0;}
.hl-steps .rung b {font: 600 44px/1 var(--cond); font-variant-numeric: tabular-nums;}
.hl-steps .rung span {font-size: 15px; line-height: 1.6; font-weight: 600;}
.stApp .hl-steps h3 {margin: 0; font: 600 24px/1.25 var(--cond); color: var(--ink);}
.stApp .hl-steps p {margin: 6px 0 0; font-size: 16px; line-height: 1.5; color: var(--ink);
  text-wrap: pretty;}
.stApp .hl-steps p.k {margin: 0; font-size: 15px; color: var(--ink-3);}
.stApp .hl-steps p.rng {margin: 4px 0 14px; color: var(--ink-2);}
.stApp p.hl-at {margin: 3px 0 0; display: flex; flex-wrap: wrap; gap: 3px 16px; font-size: 15px;
  line-height: 1.55; color: var(--ink-2);}
.hl-at span {display: inline-flex; align-items: center; gap: 7px; white-space: nowrap;}
.hl-at .td-mk {width: 11px; height: 11px; border-width: 2px;}
/* dashes, not dots: a filled dot means "measured by sensors" on this site */
.stApp ul.hl-do {margin: 6px 0 0; padding: 0; padding-inline-start: 20px;
  list-style-type: "–  ";}
.stApp .hl-do li {margin: 0; padding: 0 0 7px; font-size: 16px; line-height: 1.5;
  color: var(--ink); text-wrap: pretty;}

/* ---------- when to get help: the sand of the site's warnings ---------- */
.hl-help {display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr); gap: 16px 48px;
  align-items: center; padding: 24px 28px 20px; background: var(--caution-ground);}
.stApp .hl-help h3 {margin: 0 0 12px; font: 600 24px/1.3 var(--cond); color: var(--caution);}
.hl-help h3 i {display: inline-block; width: 28px; height: 28px; margin-inline-end: 14px;
  vertical-align: -5px; background: """
    + _SIGN
    + """ center / contain no-repeat;}
.stApp .hl-help p {margin: 0; font-size: 17px; line-height: 1.65; color: var(--ink);}
.hl-help p b {display: inline-block; font: 600 30px/1 var(--cond); padding: 0 3px;}

/* ---------- masks, at home ---------- */
.hl-two {display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 32px 56px;
  margin-top: 40px;}
.stApp .hl-two h3 {margin: 0 0 10px; font: 600 22px/1.3 var(--cond); color: var(--ink);}
.stApp .hl-list {list-style: none; margin: 0; padding: 0;}
.stApp .hl-list li {margin: 0; padding: 11px 0; border-top: 1px solid var(--line);
  font-size: 16px; line-height: 1.5; color: var(--ink); text-wrap: pretty;}

/* ---------- compare: the choices, then the cities as one line of values over the chart ------- */
.stApp .st-key-ex_cmp_bar {background: var(--surface); border-bottom: 1px solid var(--line);
  padding: 20px var(--pad) 22px; gap: 18px 40px; align-items: flex-end;}
.st-key-ex_cmp_bar > * {flex: 0 0 auto !important; width: auto !important;}
.st-key-ex_cmp_bar [data-testid="stSelectbox"] {width: 270px;}
.st-key-ex_cmp_bar [data-testid="stSelectbox"] input::placeholder {color: var(--ink);
  opacity: 1; font-weight: 600;}
.stApp .st-key-ex_cmp_bar [data-testid="stSelectbox"] input:disabled::placeholder {
  color: var(--ink-2); -webkit-text-fill-color: var(--ink-2);}
.stApp .st-key-ex_cmp_bar .st-key-cy_period {gap: 2px;}
.stApp p.cmp-k {margin: 0; font-size: 15px; line-height: 1.5; color: var(--ink-2);}
.stApp .st-key-ex_cmp_trend {padding: 44px var(--pad) 48px; gap: 18px;}
.stApp .st-key-ex_cmp_short {padding: 48px var(--pad) 52px; gap: 18px; background: var(--surface);
  border-block: 1px solid var(--line);}
.cmp-t {display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between;
  gap: 4px 24px;}
.cmp-t span.on {font-size: 16px; color: var(--ink-2);}
.stApp .st-key-cmp_chips {display: grid; gap: 0;
  grid-template-columns: repeat(4, minmax(0, 1fr)); border-block: 1px solid var(--line);}
.st-key-cmp_chips > * {width: auto !important; min-width: 0;}
.stApp .st-key-cmp_chips [class*="st-key-cmp_chip_"] {flex-wrap: nowrap; align-items: center;
  gap: 8px; padding: 12px 14px 12px 0;}
.st-key-cmp_chips [data-testid="stElementContainer"]:has(.cmp-chip) {flex: 1 1 0;
  min-width: 0; width: auto !important;}
.cmp-chip {display: flex; align-items: center; gap: 12px;}
.cmp-chip svg {flex: none;}
.cmp-chip div {min-width: 0;}
.stApp .cmp-chip p {margin: 0; display: flex; align-items: center; gap: 8px; font-size: 16px;
  line-height: 1.4; font-weight: 600; color: var(--ink);}
.cmp-chip .td-mk {width: 12px; height: 12px;}
.stApp .cmp-chip p.v {margin-top: 3px; gap: 10px; font: 600 27px/1.1 var(--cond);
  font-variant-numeric: tabular-nums;}
.cmp-chip .td-sq {flex: none; width: 14px; height: 14px;}
[class*="st-key-cmp_drop_"], [class*="st-key-cmp_drop_"] > * {width: 44px !important; flex: none;}
.stApp [class*="st-key-cmp_drop_"] button {width: 44px; height: 44px; min-height: 44px; padding: 0;
  border: 0; border-radius: 4px; background: transparent; color: var(--ink-2);
  position: relative;}
.stApp [class*="st-key-cmp_drop_"] button:hover {background: var(--sunk); color: var(--ink);}
/* the button says "Remove Lahore" to a screen reader and shows a cross */
.stApp [class*="st-key-cmp_drop_"] button p {position: absolute; width: 1px; height: 1px;
  overflow: hidden; clip-path: inset(50%); white-space: nowrap;}
[class*="st-key-cmp_drop_"] button::before, [class*="st-key-cmp_drop_"] button::after {
  content: ""; position: absolute; left: 14px; top: 21px; width: 16px; height: 2px;
  background: currentColor; transform: rotate(45deg);}
[class*="st-key-cmp_drop_"] button::after {transform: rotate(-45deg);}
.st-key-ex_cmp_trend [data-testid="stElementToolbar"] {top: -40px !important;
  bottom: auto !important; right: 0;}

/* the summary: one row per city, its days at each air level drawn at the end */
.cmp-c {display: flex; align-items: center; gap: 10px;}
.cmp-c i {flex: none; width: 16px; height: 4px;}
.stApp .ex-cmp td.big {font-size: 25px;}
.stApp .ex-cmp td.n b {font: 600 21px/1.2 var(--cond); color: var(--ink);}
.ex-cmp .cmp-avg {display: none;}
.cmp-bar {display: flex; gap: 2px; height: 28px;}
.cmp-bar span {min-width: 3px; overflow: hidden; display: grid; place-items: center;
  font: 600 15px/1 var(--cond);}
.stApp .ex-cmp p.cmp-rest {margin: 6px 0 0; font-size: 14px; line-height: 1.5;
  color: var(--ink-2);}
@media (min-width: 768px) {
  .ex-cmp {table-layout: fixed;}
  .stApp .ex-cmp :is(th, td) {padding-block: 14px;}
  .ex-cmp th:nth-child(1) {width: 19%;} .ex-cmp th:nth-child(2) {width: 9%;}
  .ex-cmp th:nth-child(3) {width: 10%;} .ex-cmp th:nth-child(4) {width: 11%;}
  .ex-cmp th:nth-child(5) {width: 12%;}
  .stApp .ex-cmp :is(td, th):nth-child(6) {padding-inline-start: 34px;}
}

/* ---------- smoke: the map with the chosen city beside it ---------- */
.stApp .st-key-ex_sm_map {padding: 44px var(--pad) 48px; gap: 22px; background: var(--surface);
  border-bottom: 1px solid var(--line);}
.stApp .st-key-ex_sm_risk {padding: 48px var(--pad) 52px; gap: 18px;}
.stApp .st-key-ex_sm_history {padding: 48px var(--pad) 44px; gap: 18px;
  background: var(--surface); border-block: 1px solid var(--line);}
.stApp .st-key-ex_sm_limits {padding: 48px var(--pad) 56px; gap: 24px;}
.st-key-ex_sm_map [data-testid="stHorizontalBlock"] {gap: 36px; flex-wrap: nowrap;}
.st-key-ex_sm_map .st-key-td_map {height: 660px;}
.st-key-ex_sm_map .st-key-td_map [data-testid="stDeckGlJsonChartZoomButton"] {top: 12px;
  right: 50px;}
.st-key-ex_sm_map .st-key-td_map [data-testid="stElementToolbar"] {top: 98px; right: 12px;}
/* the box beside the pointer may leave the map, or words at its right edge would be cut */
.st-key-ex_sm_map .deck-tooltip {white-space: nowrap;}
.st-key-ex_sm_map .st-key-td_map {z-index: 2;}
.st-key-ex_sm_map :is(.st-key-td_map, [data-testid="stDeckGlJsonChart"],
  [data-testid="stDeckGlJsonChart"] div:has(.deck-tooltip)) {overflow: visible !important;}
.stApp .st-key-sm_panel {gap: 22px;}
.stApp .sm-now p {margin: 0; font-size: 15px; line-height: 1.5; color: var(--ink-2);}
.stApp .sm-now p.v {display: flex; align-items: baseline; gap: 14px; margin: 2px 0 14px;}
.sm-now .v b {font: 600 72px/1 var(--cond); color: var(--ink);
  font-variant-numeric: tabular-nums;}
.sm-now .v span {font: 600 23px/1.3 var(--cond); color: var(--ink);}
.sm-meter {display: block; height: 8px; background: var(--navy-2);}
.sm-now .sm-meter {height: 10px;}
.sm-meter i {display: block; height: 100%; background: var(--fire);}
.sm-now dl {margin: 20px 0 0; border-bottom: 1px solid var(--line);}
.sm-now dl > div {display: flex; justify-content: space-between; align-items: center; gap: 16px;
  padding: 10px 0; border-top: 1px solid var(--line);}
.sm-now dt {font-size: 15px; font-weight: 400; line-height: 1.5; color: var(--ink-2);}
.sm-now dd {margin: 0; display: flex; align-items: center; gap: 9px; font-size: 16px;
  font-weight: 600; color: var(--ink);}
.sm-now dd b {font: 600 21px/1.2 var(--cond); font-variant-numeric: tabular-nums;}
.sm-arrow {flex: none; fill: none; stroke: var(--teal); stroke-width: 2; stroke-linecap: round;
  stroke-linejoin: round;}
:is(.sm-now, .sm-pm) .td-mk {width: 12px; height: 12px;}

/* all cities */
.sm-score {display: grid; grid-template-columns: 2.2em minmax(60px, 1fr); align-items: center;
  gap: 14px;}
.sm-score b {font: 600 21px/1.2 var(--cond); color: var(--ink); text-align: end;}
.stApp .ex-smoke :is(td.n, .sm-pm) b {font: 600 19px/1.2 var(--cond); color: var(--ink);}
.sm-wind {display: flex; align-items: center; gap: 10px;}
.sm-pm {display: flex; align-items: center; gap: 12px;}
.sm-pm > b {flex: none; min-width: 1.8em; text-align: end;}
.st-key-ex_sm_risk [data-testid="stExpander"] {margin-top: 12px;}
@media (min-width: 768px) {
  .ex-smoke {table-layout: fixed;}
  .ex-smoke th:nth-child(1) {width: 15%;} .ex-smoke th:nth-child(2) {width: 22%;}
  .ex-smoke th:nth-child(3) {width: 11%;} .ex-smoke th:nth-child(4) {width: 12%;}
  .ex-smoke th:nth-child(5) {width: 16%;}
  .stApp .ex-smoke :is(td, th):nth-child(5) {padding-inline-start: 36px;}
}

/* the past, and what the score can say */
.st-key-sm_histhead {align-items: flex-end; justify-content: space-between; gap: 14px 32px;}
.st-key-sm_histpick [data-testid="stSelectbox"] {width: 220px;}
.stApp p.sm-day {margin: 0; display: flex; flex-wrap: wrap; align-items: center; gap: 4px 28px;
  font-size: 16px; line-height: 1.5; color: var(--ink-2);}
.sm-day b {color: var(--ink); font-weight: 600;}
.sm-day span {display: inline-flex; align-items: center; gap: 7px;}
.sm-day span b {font: 600 20px/1.2 var(--cond);}
.sm-limits {display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 36px 48px;}
.sm-limits h3 [data-testid="stHeaderActionElements"] {display: none;}
.stApp .sm-limits h3 {margin: 0 0 8px; padding: 0; font: 600 21px/1.35 var(--cond);
  color: var(--ink);}
.stApp .sm-limits p {margin: 0; font-size: 16px; line-height: 1.55; color: var(--ink-2);
  max-width: 60ch; text-wrap: pretty;}
.sm-limits p b {color: var(--ink);}
.stApp :is(.sm-two, .sm-cities) p {margin-top: 10px; font-size: 14px; color: var(--ink-3);}
.sm-two > div {display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: baseline;
  gap: 6px 12px; margin-top: 14px;}
.sm-two span {font-size: 15px; line-height: 1.5; color: var(--ink-2);}
.sm-two b {font: 600 30px/1.1 var(--cond); color: var(--ink);}
.sm-two i {grid-column: 1 / -1; height: 10px; background: var(--bar);}
.sm-two i.q {background: var(--ink-3);}
.sm-cities > div {display: grid; grid-template-columns: repeat(10, 20px); gap: 8px;
  margin-top: 22px;}
.sm-cities i {box-sizing: border-box; height: 20px; border: 2px solid var(--ink-3);}
.sm-cities i.y {border-color: var(--bar); background: var(--bar);}

/* ---------- get alerts: how to get them, and the check of a message ---------- */
.stApp .st-key-ex_nt_two {gap: 0; border-bottom: 1px solid var(--line);}
.st-key-ex_nt_two > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] {gap: 0;}
.st-key-ex_nt_two [data-testid="stColumn"] {padding: 44px var(--pad) 48px; min-width: 0;}
.st-key-ex_nt_two [data-testid="stColumn"]:has(.st-key-nt_verify) {background: var(--surface);}
.st-key-ex_nt_two [data-testid="stColumn"] + [data-testid="stColumn"] {
  border-inline-start: 1px solid var(--line);}
.stApp :is(.st-key-nt_how, .st-key-nt_verify) {gap: 20px;}
.stApp .nt-steps {list-style: none; margin: 0; padding: 0;}
.stApp .nt-steps li {display: grid; grid-template-columns: 52px minmax(0, 1fr); margin: 0;
  text-align: start;
  padding: 18px 0; border-top: 1px solid var(--line); font-size: 16px; line-height: 1.6;
  color: var(--ink);}
.nt-steps .no {font: 600 34px/1 var(--cond); color: var(--teal);}
.stApp .nt-steps code {display: inline-block; padding: 1px 10px; background: var(--sunk);
  border: 1px solid var(--edge); border-radius: 4px; color: var(--ink); font-size: 15px;
  font-weight: 600; overflow-wrap: anywhere;}
.st-key-nt_open {gap: 12px;}
.st-key-nt_open > * {flex: 1 1 220px !important;}
.stApp .st-key-nt_open a, .stApp .st-key-nt_check button {min-height: 48px; border-radius: 4px;
  background: transparent; border: 1px solid var(--edge); color: var(--ink);}
.stApp :is(.st-key-nt_open a, .st-key-nt_check button) p {font-size: 16px; font-weight: 600;
  color: inherit;}
.stApp :is(.st-key-nt_open a, .st-key-nt_check button):hover {background: var(--sunk);
  border-color: var(--teal); color: var(--ink);}
.stApp .st-key-nt_open a[data-testid$="primary"] {background: var(--teal);
  border-color: var(--teal); color: var(--ground);}
.stApp .st-key-nt_open a[data-testid$="primary"]:hover {background: var(--ink);
  border-color: var(--ink);}
.stApp p.nt-small {margin: 0; font-size: 15px; line-height: 1.55; color: var(--ink-2);
  max-width: 76ch; overflow-wrap: anywhere;}
.nt-small a {color: var(--teal);}
.st-key-nt_ask {gap: 10px; flex-wrap: nowrap;}
.st-key-nt_ask > :first-child {flex: 1 1 auto; min-width: 0;}
.st-key-nt_ask > :last-child {flex: 0 0 auto; width: auto !important;}
.stApp .st-key-nt_check button {padding: 0 20px;}
.st-key-nt_ask [data-testid="stWidgetLabel"] p {font-size: 15px; color: var(--ink-2);}
.st-key-nt_ask [data-testid="stTextInputRootElement"] {height: 48px; background: var(--sunk);
  border: 1px solid var(--edge); border-radius: 4px;}
.stApp .st-key-nt_ask [data-testid="stTextInputRootElement"]:focus-within {
  border-color: var(--teal);}
.stApp .st-key-nt_ask input {background: transparent; color: var(--ink); direction: ltr;
  -webkit-text-fill-color: var(--ink); font: 600 18px ui-monospace, Consolas, monospace;}
/* the sign of the keyboard goes round the whole box, not only the text in it */
.stApp :is(.st-key-nt_how, .st-key-nt_ask) input:focus-visible {outline: none !important;}
.stApp .st-key-nt_how [data-testid="stSelectbox"] [role="group"]:focus-within,
.stApp .st-key-nt_ask [data-testid="stTextInputRootElement"]:focus-within {
  outline: 2px solid var(--teal); outline-offset: 1px;}
.st-key-nt_ask [data-testid="InputInstructions"] {display: none;} /* the button says it */
.stApp p.nt-said {margin: 0; display: flex; gap: 12px; font-size: 16px; line-height: 1.55;
  color: var(--ink);}
.nt-said svg {flex: none; fill: none; stroke: var(--teal); stroke-width: 2;
  stroke-linecap: round; stroke-linejoin: round;}
.nt-said b {font-weight: 600;}
.stApp p.nt-said.bad {padding: 16px 18px; background: var(--caution-ground);
  border-inline-start: 2px solid var(--caution); color: var(--caution);}
.nt-said.bad svg {stroke: var(--caution);}
.nt-found article {padding: 16px 20px; background: var(--ground); border: 1px solid var(--edge);}
.nt-found article + article {border-top: 0;}
.stApp .nt-found h3 {margin: 0; padding: 0; font: 600 17px/1.45 'IBM Plex Sans', sans-serif;
  color: var(--ink);}
.nt-found h3 [data-testid="stHeaderActionElements"] {display: none;}
.stApp .nt-found p.when {margin: 2px 0 10px; font-size: 14px; color: var(--ink-2);}
.stApp .nt-found .aq-msg {margin: 0; padding: 0; border: 0; background: transparent;
  font-size: 16px; line-height: 1.55; color: var(--ink); white-space: pre-line;}

/* the outlook of every city */
.stApp .st-key-ex_nt_outlook {padding: 48px var(--pad) 56px; gap: 18px;}
.nt-pm {display: flex; align-items: center; gap: 14px;}
.stApp .nt-pm > b {flex: none; min-width: 40px; text-align: right; font: 600 22px/1.1 var(--cond);
  color: var(--ink); font-variant-numeric: tabular-nums;}
.nt-src {display: flex; align-items: center; gap: 10px; font-size: 15px;}
.nt-src .td-mk {width: 12px; height: 12px;}
.nt-src .td-mk.p {width: 10px; height: 10px; border-color: var(--teal);}
.stApp p.nt-star {margin: 0; display: flex; align-items: baseline; gap: 10px; font-size: 15px;
  line-height: 1.55; color: var(--ink-2);}
.nt-star .td-mk {width: 12px; height: 12px;}
.stApp .nt-notes {list-style: none; margin: 0; padding: 0; max-width: 96ch;}
.stApp .nt-notes li {margin: 0; text-align: start; padding: 10px 0; font-size: 15px;
  line-height: 1.55; color: var(--ink-2);}
.nt-notes li + li {border-top: 1px solid var(--line);}
@media (min-width: 768px) {
  .ex-outlook {table-layout: fixed;}
  .ex-outlook th:nth-child(1) {width: 17%;} .ex-outlook th:last-child {width: 27%;}
}

/* ---------- words explained: the six levels, the list of terms, three groups ---------- */
.stApp [class*="st-key-ex_wd_"] {padding: 46px var(--pad) 50px; gap: 20px;
  border-top: 1px solid var(--line);}
.stApp .st-key-ex_wd_levels {border-top: 0; background: var(--surface);
  border-bottom: 1px solid var(--line); padding-block: 40px 44px;}
.stApp .st-key-ex_wd_0 {border-top: 0;}
.stApp .st-key-ex_wd_1 {background: var(--surface);}
.stApp .wd-six {list-style: none; margin: 6px 0 0; padding: 0; display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 24px 3px;}
.stApp .wd-six li {margin: 0; padding: 0; text-align: start;}
.wd-six i {display: block; height: 20px;}
.wd-six b {display: block; margin-top: 12px; padding-inline-end: 14px; font-size: 16px;
  font-weight: 600; line-height: 1.3; color: var(--ink);}
.wd-six bdi {display: block; margin-top: 4px; font: 600 22px/1.2 var(--cond);
  color: var(--ink-2); font-variant-numeric: tabular-nums;}
.wd-index {padding: 30px var(--pad) 0;}
.stApp .wd-index h2 {margin: 0; padding: 0; font: 600 22px/1.25 var(--cond); color: var(--ink);}
:is(.wd-index h2) [data-testid="stHeaderActionElements"] {display: none;}
.stApp .wd-index ul {list-style: none; margin: 6px 0 0; padding: 0; display: flex;
  flex-wrap: wrap; gap: 0 26px;}
.stApp .wd-index li {margin: 0; padding: 0;}
.stApp .wd-index a {display: inline-flex; align-items: center; min-height: 44px;
  font-size: 16px; color: var(--teal); text-decoration: none;}
.stApp .wd-index a:hover {text-decoration: underline; text-underline-offset: 4px;}
.stApp .wd-list {margin: 0;}
.wd-list > div {display: grid; gap: 8px 36px; padding: 24px 0; align-items: start;
  grid-template-columns: minmax(0, 250px) minmax(0, 1fr) minmax(0, 300px);
  border-top: 1px solid var(--line); scroll-margin-top: 90px;}
.stApp .wd-list dt {margin: 0; font: 600 23px/1.25 var(--cond); color: var(--ink);}
.stApp .wd-list dd {margin: 0;}
.stApp .wd-list dd.pic {align-self: center;}
.stApp .wd-list dd:not(.pic) p {margin: 0; max-width: 64ch; font-size: 16px; line-height: 1.55;
  color: var(--ink);}
.stApp .wd-list ul {list-style: none; margin: 0; padding: 0; max-width: 66ch;}
.stApp .wd-list li {margin: 0; padding: 0 0 10px; display: grid; font-size: 16px;
  grid-template-columns: 14px minmax(0, 1fr); gap: 12px; line-height: 1.55; color: var(--ink);}
.wd-list li .td-mk {margin-top: .35em;}
.wd-hair {display: flex; align-items: center; gap: 18px;}
.wd-hair svg {flex: none; fill: var(--sunk); stroke: var(--edge);}
.wd-hair .dot {fill: var(--teal); stroke: none;}
.stApp :is(.wd-hair p, p.wd-dia) {margin: 0; font-size: 14px; line-height: 1.6;
  color: var(--ink-2);}
.stApp .wd-limit p {margin: 0; display: flex; align-items: center; gap: 2px;}
.stApp .wd-limit p + p {margin-top: 10px;}
.wd-limit i {width: 34px; height: 12px; background: var(--ink-3);}
.wd-limit .one i {background: var(--ink);}
.wd-limit b {margin-inline-start: 8px; font: 600 18px/1 var(--cond); color: var(--ink);}
.wd-ages {display: flex; gap: 2px; max-width: 300px;}
.wd-ages span {flex: 16; font-size: 14px; line-height: 1.4; text-align: end;
  color: var(--ink-2); white-space: nowrap;}
.wd-ages i {display: block; box-sizing: border-box; height: 12px; margin-bottom: 6px;
  background: var(--ink);}
.wd-ages span:nth-child(2) {flex: 14;} .wd-ages span:nth-child(2) i {background: var(--ink-3);}
.wd-ages span:nth-child(3) {flex: 34;} .wd-ages span:nth-child(3) i {background: var(--edge);}
.wd-ages span:nth-child(4) {flex: 14;}
.wd-ages span:nth-child(4) i {background: transparent; border: 1px dashed var(--edge);}
.stApp p.wd-dia {display: flex; align-items: center; gap: 12px;}
.wd-dia .td-mk.p {border-color: var(--teal); width: 14px; height: 14px; margin: 0 4px;}

/* ---------- smaller screens ---------- */
@media (max-width: 1180px) {
  /* no room beside the map: the box stands at the bottom of it */
  .st-key-ex_sm_map .deck-tooltip {transform: none !important;
    inset: auto 10px 10px auto !important;}
  .st-key-ex_sm_map [data-testid="stHorizontalBlock"] {flex-direction: column; gap: 26px;}
  .st-key-ex_sm_map [data-testid="stColumn"] {width: 100% !important; flex: none;}
  .sm-limits {grid-template-columns: minmax(0, 1fr);}
  .stApp .ex-smoke :is(td, th):nth-child(5) {padding-inline-start: 22px;}
  .stApp .wd-six {grid-template-columns: repeat(3, minmax(0, 1fr));}
  .wd-list > div {grid-template-columns: minmax(0, 200px) minmax(0, 1fr);}
  .stApp .wd-list dd.pic {grid-column: 2; margin-top: 10px;}
  .st-key-ex_nt_two > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] {
    flex-direction: column;}
  .st-key-ex_nt_two [data-testid="stColumn"] {width: 100% !important; flex: none;}
  .st-key-ex_nt_two [data-testid="stColumn"] + [data-testid="stColumn"] {
    border-inline-start: 0; border-top: 1px solid var(--line);}
}
@media (min-width: 768px) and (max-width: 1180px) {
  .ex-smoke th:nth-child(1) {width: 14%;} .ex-smoke th:nth-child(2) {width: 17%;}
  .ex-smoke th:nth-child(5) {width: 17%;}
  .stApp .ex-smoke :is(td, th):nth-child(5) {padding-inline-start: 16px;}
  .sm-wind {gap: 7px;} .sm-pm {gap: 9px;} .sm-score {gap: 10px;}
  .stApp .st-key-cmp_chips {grid-template-columns: repeat(2, minmax(0, 1fr));}
  .st-key-cmp_chips > :nth-child(n + 3) {border-top: 1px solid var(--line);}
  .ex-cmp th:nth-child(1) {width: 17%;}
  .stApp .ex-cmp :is(td, th):nth-child(6) {padding-inline-start: 22px;}
  .stApp .hl-steps > li {grid-template-columns: 84px minmax(0, 1fr) minmax(0, 1.4fr);}
  .hl-steps .rung {grid-row: 1 / 3;}
  .stApp .hl-steps .what {border: 0; padding-bottom: 0;}
  .stApp .hl-steps .who {grid-area: 2 / 2; padding-top: 14px;}
  .hl-steps .do {grid-area: 1 / 3 / 3 / 4;}
}
@media (max-width: 767px) {
  .stApp .st-key-hl_levels {padding-block: 32px 40px;}
  .stApp .st-key-hl_tips {padding-block: 36px 40px; gap: 18px;}
  .stApp .hl-steps > li {grid-template-columns: 52px minmax(0, 1fr); gap: 0 16px;}
  .stApp .hl-steps .rung {grid-row: 1 / 4; justify-content: flex-start; padding: 22px 2px;}
  .hl-steps .rung b {font-size: 32px;} .hl-steps .rung span {font-size: 13px;}
  .stApp .hl-steps > li > div:not(.rung) {grid-column: 2; border: 0; padding: 0 0 16px;}
  .stApp .hl-steps > li > div.what {padding-top: 20px;}
  .stApp .hl-steps > li > div.do {border-bottom: 1px solid var(--line);}
  .hl-help {grid-template-columns: minmax(0, 1fr); padding: 20px 18px;}
  .hl-two {grid-template-columns: minmax(0, 1fr); margin-top: 32px;}
  .stApp :is(.st-key-ex_sm_map, .st-key-ex_sm_risk, .st-key-ex_sm_history, .st-key-ex_sm_limits) {
    padding-block: 32px 36px;}
  .st-key-ex_sm_map .st-key-td_map {height: 390px; margin-inline: calc(-1 * var(--pad));
    width: calc(100% + 2 * var(--pad)) !important; max-width: none;}
  .st-key-sm_histhead {flex-direction: column; align-items: stretch;}
  .st-key-sm_histhead > * {flex: none !important; width: 100% !important; height: auto !important;}
  .st-key-sm_histpick, .st-key-sm_histpick :is([data-testid="stElementContainer"],
    [data-testid="stSelectbox"]) {width: 100% !important;}
  .stApp .ex-smoke :is(td, th):nth-child(5) {padding: 0;}
  .sm-score {grid-template-columns: auto minmax(60px, 1fr);}
  .sm-score b {min-width: 1.4em; text-align: start;}
  .stApp .ex-smoke td.n {white-space: nowrap;}
  :is(.sm-wind, .sm-pm) {display: inline-flex; vertical-align: middle; gap: 8px;}
  .sm-pm > b {min-width: 0;}
  .sm-now .v b {font-size: 64px;}
  .st-key-ex_nt_two [data-testid="stColumn"] {padding-block: 32px 36px;}
  .stApp .st-key-ex_nt_outlook {padding-block: 32px 40px;}
  .stApp [class*="st-key-ex_wd_"] {padding-block: 32px 36px;}
  .stApp .wd-six {grid-template-columns: repeat(2, minmax(0, 1fr));}
  .wd-index {padding-top: 24px;}
  .wd-list > div {grid-template-columns: minmax(0, 1fr); padding: 20px 0;
    scroll-margin-top: 130px;}
  .stApp .wd-list dd.pic {grid-column: 1;}
  .stApp .nt-steps li {grid-template-columns: 40px minmax(0, 1fr); padding: 14px 0;}
  :is(.nt-pm, .nt-src) {display: inline-flex; vertical-align: middle; gap: 10px;}
  .stApp .nt-pm > b {min-width: 0;}
  .stApp .st-key-ex_cmp_bar {flex-direction: column; align-items: stretch; gap: 16px;}
  .st-key-ex_cmp_bar > *, .st-key-ex_cmp_bar [data-testid="stSelectbox"],
  .st-key-ex_cmp_bar [data-testid="stElementContainer"] {width: 100% !important;}
  .stApp :is(.st-key-ex_cmp_trend, .st-key-ex_cmp_short) {padding-block: 32px 36px;}
  .stApp .st-key-cmp_chips {grid-template-columns: minmax(0, 1fr);}
  .stApp .st-key-cmp_chips [class*="st-key-cmp_chip_"] {padding: 6px 0;}
  .st-key-cmp_chips > * + * {border-top: 1px solid var(--line);}
  .cmp-chip div {flex: 1; display: flex; align-items: center; justify-content: space-between;}
  .stApp .cmp-chip p.v {margin: 0;}
  .ex-cmp .cmp-avg {display: inline; font: 400 14px 'IBM Plex Sans', 'Noto Nastaliq Urdu',
    sans-serif; color: var(--ink-3); margin-inline-end: 8px;}
  .stApp .ex-cmp tbody td.n b {font-size: 19px;}
  .stApp .ex-cmp .plot {order: 1; margin-top: 6px;}
}
</style>
"""
)

# Urdu: right to left, and lines tall enough for Nastaliq
CSS_PAGES_UR = """
<style>
.stApp :is(.hl-steps, .hl-help, .hl-two) :is(h3, h3 *, p, li, span), .stApp p.hl-at {
  font-family: 'IBM Plex Sans', 'Noto Nastaliq Urdu', sans-serif;}
:is(.st-key-hl_levels, .st-key-hl_tips) {direction: rtl;}
.stApp :is(.hl-steps, .hl-help, .hl-two) h3 {font-size: 20px; line-height: 2;}
.stApp .hl-steps p, .stApp p.hl-at, .stApp .hl-do li, .stApp .hl-list li {line-height: 2.05;}
.stApp .hl-steps p {margin-top: 0;}
.stApp .hl-steps p.rng {margin: 0 0 8px;}
.hl-steps .rung span {line-height: 2;}
.stApp .hl-do li {padding-bottom: 2px;}
.stApp .hl-list li {padding-block: 6px;}
.stApp .hl-help p {line-height: 2.2;}
.stApp .hl-help p b {font-family: 'IBM Plex Sans Condensed', sans-serif;}
.stApp :is(.sm-now p, .sm-now .v span, .sm-now dt, .sm-now dd, .sm-day, .sm-day > b,
  .sm-limits h3, .sm-limits h3 span, .sm-limits p, .sm-two span) {
  font-family: 'IBM Plex Sans', 'Noto Nastaliq Urdu', sans-serif; line-height: 2.05;}
.stApp .sm-limits h3 {font-size: 19px; line-height: 2;}
.sm-now dl > div {padding-block: 5px;}
.stApp p.sm-day {margin-bottom: 22px;} /* room for the tools of the chart, above its right end */
.stApp :is(.nt-steps li > span, .nt-small, .nt-said b, .nt-found h3, .nt-found h3 span,
  .nt-found p, .nt-star, .nt-notes li, .nt-src span),
.stApp :is(.st-key-nt_open a, .st-key-nt_check button, .st-key-nt_ask) p {
  font-family: 'IBM Plex Sans', 'Noto Nastaliq Urdu', sans-serif;}
.stApp :is(.nt-steps li, p.nt-small, p.nt-said, .nt-found h3, .nt-found p, .nt-found .aq-msg,
  p.nt-star, .nt-notes li) {line-height: 2.1;}
.nt-steps .no {line-height: 1.6;}
.stApp .nt-steps li {padding-block: 10px;}
.stApp .nt-steps code {line-height: 1.7;}
.st-key-nt_ask [data-testid="stTextInput"] input {text-align: right;}
.stApp :is(.st-key-nt_open a, .st-key-nt_check button) p {line-height: 2;}
.stApp :is(.wd-six b, .wd-index h2, .wd-index h2 span, .wd-index a, .wd-list dt, .wd-list p,
  .wd-list li, .wd-list li span, .wd-ages span) {
  font-family: 'IBM Plex Sans', 'Noto Nastaliq Urdu', sans-serif;}
.wd-index {direction: rtl;}
.stApp .wd-list dt {font-size: 20px; line-height: 2;}
.stApp .wd-index h2 {font-size: 20px; line-height: 2;}
.stApp :is(.wd-list dd:not(.pic) p, .wd-list li, .wd-hair p, p.wd-dia) {line-height: 2.1;}
.stApp .wd-list li {padding-bottom: 4px;}
.wd-list li .td-mk {margin-top: .65em;}
.wd-six b {line-height: 1.9;}
.wd-six bdi {text-align: right;}
.wd-ages span {line-height: 1.9;}
/* in Urdu the map stands at the edge of the screen: its box stands at the bottom of it */
.st-key-ex_sm_map .deck-tooltip {transform: none !important;
  inset: auto 10px 10px auto !important;}
.stApp :is(.cmp-k, .cmp-t span.on, .cmp-chip p, .cmp-rest) {
  font-family: 'IBM Plex Sans', 'Noto Nastaliq Urdu', sans-serif; line-height: 2;}
.stApp .cmp-chip p.v {font-family: 'IBM Plex Sans Condensed', sans-serif; line-height: 1.1;}
.stApp .ex-cmp p.cmp-rest {line-height: 2;}
@media (min-width: 768px) {
  .st-key-ex_cmp_bar [data-testid="stSelectbox"] {width: 320px;}
  .stApp .ex-cmp :is(th, td) {padding-block: 9px;}
}
.stApp .st-key-cmp_chips [class*="st-key-cmp_chip_"] {padding: 8px 0 12px 14px;}
</style>
"""
