"""The My city page in the dark look: only its own blocks (classes and keys start with cy-/cy_).
Colours, frame, menu, titles, marks and keys come from theme_today.py, loaded just before."""

CSS_CITY = """
<style>
/* ---------- title row with the city list ---------- */
.stApp .st-key-cy_head {gap: 0 24px; padding-right: calc(14rem + var(--tools)); min-height: 4.5rem;
  flex-wrap: nowrap;}
.st-key-cy_head .td-head {padding-right: 0;}
.st-key-cy_head > [data-testid="stElementContainer"] {flex: 0 0 auto; width: auto !important;}
.st-key-cy_head [data-testid="stSelectbox"] {display: flex; align-items: center; gap: 10px;}
.st-key-cy_head [data-testid="stSelectbox"] [data-testid="stWidgetLabel"] {margin: 0;
  min-height: 0; width: auto;}
.st-key-cy_head [data-testid="stSelectbox"] [data-testid="stWidgetLabel"] p {font-size: 15px;
  color: var(--ink-2); white-space: nowrap;}
.st-key-cy_head [data-testid="stSelectbox"] > div:last-child {width: 200px;}
.st-key-cy_head [data-testid="stSelectbox"] :is([role="group"], [data-baseweb="select"] > div) {
  background: var(--sunk) !important; border: 1px solid var(--edge) !important;
  border-radius: 4px; min-height: 44px;
}
.st-key-cy_head [data-testid="stSelectbox"] :is(input, [data-baseweb="select"] div) {
  font-size: 16px; font-weight: 600; color: var(--ink) !important;
  -webkit-text-fill-color: var(--ink); cursor: pointer;
}
.st-key-cy_head [data-testid="stSelectbox"] svg {color: var(--teal); fill: currentColor;}
@media (min-width: 1181px) {
  [data-testid="stLayoutWrapper"]:has(> .st-key-cy_head) {position: sticky; top: 0; z-index: 50;
    background: var(--ground); border-bottom: 1px solid var(--line);}
  .st-key-cy_head [data-testid="stElementContainer"]:has(.td-head) {position: static;
    border: 0;}
}

/* Streamlit's own toolbar is an empty box over the title row: presses go through it to the list */
.stApp [data-testid="stToolbar"] {pointer-events: none;}
.stApp [data-testid="stToolbar"] :is(button, a) {pointer-events: auto;}
/* the small buttons of a chart: dark, and inside the chart instead of over the period buttons */
[data-testid="stElementContainer"]:has([data-testid="stVegaLiteChart"])
  [data-testid="stElementToolbarButtonContainer"] {background: var(--sunk); color: var(--ink);
  border: 1px solid var(--edge); border-radius: 4px;}
:is(.st-key-cy_trend, .st-key-cy_more) [data-testid="stElementToolbar"] {
  top: 12px !important;
  bottom: auto !important; right: 14px;}

/* the way to the phone alerts, at the end of the smog strip */
.st-key-smog_strip [data-testid="stPageLink"] a:hover {background: transparent;}
.stApp .st-key-smog_strip [data-testid="stPageLink"] :is(p, span) {color: var(--teal);
  font-size: 16px; font-weight: 600;}

/* ---------- the air now ---------- */
.stApp .st-key-cy_now {gap: 0; background: var(--surface); border-bottom: 1px solid var(--line);}
.st-key-cy_now > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] {gap: 0;
  align-items: stretch;}
.st-key-cy_now [data-testid="stColumn"] {padding: 34px var(--pad) 36px;}
.st-key-cy_now [data-testid="stColumn"] + [data-testid="stColumn"] {
  border-inline-start: 1px solid var(--line);}
.stApp .cy-now p, .stApp .cy-do p {margin: 0;}
.cy-now .k {font-size: 16px; line-height: 1.5; color: var(--ink-2);}
.cy-now .n {display: flex; flex-wrap: wrap; align-items: flex-end; gap: 10px 28px;
  margin: 8px 0 18px;}
.stApp .cy-now p.v {font: 600 108px/.92 var(--cond); color: var(--ink); white-space: nowrap;
  font-variant-numeric: tabular-nums; letter-spacing: -.01em;
  word-spacing: -.16em;}
.cy-now .v small {font: 400 18px 'IBM Plex Sans', sans-serif; letter-spacing: 0;
  word-spacing: 0;  color: var(--ink-2);}
.td-lv {display: inline-flex; align-items: center; gap: 9px; font-weight: 600;
  color: var(--ink);}
.stApp .cy-now p.lv {font-size: 21px; line-height: 1.35;}
.stApp .cy-now p.src {display: flex; align-items: center; gap: 9px; margin-top: 7px;
  font-size: 16px; line-height: 1.5; color: var(--ink-2);}
.stApp .cy-now p.src.td-warn {color: var(--caution);}
.cy-now .aq-scale {max-width: none; margin: 0; padding-top: 6px;}
.cy-now .aq-scale .bar i {height: 13px; border-radius: 0 !important;}
.cy-now .aq-scale .mark {top: -8px; height: 29px; border-radius: 0;
  box-shadow: 0 0 0 2px var(--surface);}
.cy-now .aq-scale .ends {text-align: left; font-size: 14px; color: var(--ink-3); margin-top: 12px;}
.cy-do h2, .cy-about h2 {margin: 0 0 8px; font: 600 20px/1.3 var(--cond); color: var(--ink);}
.stApp .cy-do p {font-size: 17px; line-height: 1.55; color: var(--ink); max-width: 60ch;}
.stApp .cy-do p.who {margin-top: 18px; font-size: 16px; color: var(--ink-2);}
.cy-do .who b {font: 600 27px/1.1 var(--cond); color: var(--ink);}
:is(.st-key-cy_now, .st-key-cy_more) [data-testid="stPageLink"] a {padding: 0; min-height: 44px;
  background: transparent;}
:is(.st-key-cy_now, .st-key-cy_more) [data-testid="stPageLink"] :is(p, span) {color: var(--teal);
  font-weight: 600; font-size: 16px;}
:is(.st-key-cy_now, .st-key-cy_more) [data-testid="stPageLink"] a:hover p {
  text-decoration: underline;}

/* ---------- not a plain measurement: said in the sand of a warning, full width ---------- */
.stApp .st-key-cy_warn {gap: 0; background: var(--caution-ground);
  border-bottom: 1px solid var(--line); padding: 6px var(--pad);}
:is(.st-key-cy_warn, .st-key-cy_fcnotes) [data-testid="stAlertContainer"] {
  background: transparent; border: 0; padding: 8px 0;}
:is(.st-key-cy_warn, .st-key-cy_fcnotes) [data-testid="stAlertContainer"] p {
  color: var(--ink-2); font-size: 16px; line-height: 1.55;}
:is(.st-key-cy_warn, .st-key-cy_fcnotes) [data-testid="stAlertContainer"]
  :is(strong, [data-testid="stIconMaterial"], [data-testid="stAlertDynamicIcon"]) {
  color: var(--caution);}

/* ---------- about this number ---------- */
.stApp .st-key-cy_about {padding: 34px var(--pad) 36px; border-bottom: 1px solid var(--line);}
.cy-about dl {margin: 14px 0 0; display: grid; gap: 22px 32px;
  grid-template-columns: repeat(3, minmax(0, 1fr));}
.cy-about dl > div {border-top: 1px solid var(--line); padding-top: 12px;}
.cy-about dt {font-size: 16px; line-height: 1.45; font-weight: 400; color: var(--ink-2);}
.cy-about dd {margin: 4px 0 0; font: 600 22px/1.35 var(--cond); color: var(--ink);
  font-variant-numeric: tabular-nums;}
.stApp .cy-about dl p {margin: 2px 0 0; font-size: 15px; color: var(--ink-3);}
.stApp .cy-about p.td-small {margin-top: 22px; color: var(--ink-2);}

/* ---------- past days and the days ahead ---------- */
.stApp .st-key-cy_trend {padding: 52px var(--pad) 56px; gap: 20px;}
.st-key-cy_trendhead {align-items: end; justify-content: space-between; gap: 16px 32px;}
.st-key-cy_period [data-testid="stButtonGroup"] > div {gap: 0; flex-wrap: nowrap;}
.st-key-cy_period [data-testid="stButtonGroup"] button {
  height: 46px; padding: 0 14px; border: 1px solid var(--edge); border-radius: 0;
  margin: 0 0 0 -1px; background: transparent; color: var(--ink-2);
}
.st-key-cy_period [data-testid="stButtonGroup"] button p {font-size: 15px; font-weight: 600;
  color: inherit; white-space: nowrap;}
.st-key-cy_period [data-testid="stButtonGroup"] button:hover {background: var(--sunk);
  color: var(--ink);}
.st-key-cy_period [data-testid="stButtonGroup"]
  button:is([aria-checked="true"], [data-selected="true"], [kind$="Active"]) {
  background: var(--ink); color: var(--ground); border-color: var(--ink);}
.st-key-cy_trend .td-key {flex-direction: column;}
.cy-dash {display: inline-block; width: 24px; border-top: 2px dashed #7f95a8;}

/* ---------- forecast: days side by side with lines between them, no boxes ---------- */
.stApp .st-key-cy_fc {background: var(--surface); border-block: 1px solid var(--line);
  padding: 50px 0 0; gap: 0;}
.st-key-cy_fc .td-title {padding: 0 var(--pad) 28px;}
.stApp .st-key-cy_days {gap: 0; border-top: 1px solid var(--line);}
.st-key-cy_days [data-testid="stHorizontalBlock"] {gap: 0; align-items: stretch;}
.st-key-cy_days [data-testid="stColumn"] + [data-testid="stColumn"] {
  border-inline-start: 1px solid var(--line);}
.st-key-cy_days [data-testid="stMarkdownContainer"] {margin: 0;}
.st-key-cy_days .aq-card {background: transparent; border: 0; border-radius: 0; box-shadow: none;
  padding: 26px var(--pad) 30px; margin: 0; height: auto;}
.st-key-cy_days .aq-fc .aq-fc-head {display: block;}
.st-key-cy_days h3 {margin: 0 0 12px; font: 600 20px/1.35 var(--cond); color: var(--ink);}
.st-key-cy_days h3 .aq-date {display: inline-block; margin-inline-start: 9px; font: 400 16px/1.4
  'IBM Plex Sans', sans-serif; color: var(--ink-2);}
.st-key-cy_days .aq-prov {display: inline-block; border-radius: 0; padding: 4px 11px;
  font-size: 15px; font-weight: 400; background: transparent; color: var(--ink-2);
  border: 1px solid var(--edge); white-space: normal;}
.st-key-cy_days .aq-prov-forecast {border: 1px dashed var(--teal); color: var(--teal);}
.st-key-cy_days .aq-fc-made {margin-top: 12px; font-size: 15px; line-height: 1.5;
  color: var(--ink-3);}
.st-key-cy_days .aq-fc-main {margin: 16px 0 0; font-size: 16px; color: var(--ink-2);}
.st-key-cy_days .aq-fc-main > b {display: block; font: 600 54px/1.1 var(--cond);
  color: var(--ink); margin: 4px 0 6px;}
.st-key-cy_days .aq-fc-main > b::after {content: " µg/m³"; font: 400 16px 'IBM Plex Sans',
  sans-serif; color: var(--ink-2);}
.st-key-cy_days .aq-fc-main:not(.own) > b {color: var(--ink-2);}
.st-key-cy_days .aq-fc-main .td-lv {font-size: 18px;}
.st-key-cy_days .aq-fc-main > i {display: block; margin: 6px 0 0; font: 600 24px/1.3 var(--cond);
  color: var(--caution);}
.st-key-cy_days .aq-fc-other {border-top: 1px solid var(--line); margin-top: 16px;
  padding-top: 14px; font-size: 16px; line-height: 1.55; color: var(--ink-2);}
.st-key-cy_days .aq-fc-other b {font: 600 20px/1.2 var(--cond); color: var(--ink);
  margin-inline-end: 8px;}
.st-key-cy_days .aq-fc-other .td-lv {font-weight: 400; color: var(--ink-2);}
.st-key-cy_days .aq-muted {margin-top: 8px; font-size: 15px; line-height: 1.55;
  color: var(--ink-2);}
.st-key-cy_days .aq-range {height: 20px; margin: 20px 0 10px;}
.st-key-cy_days .aq-range i {height: 12px; background: var(--sunk);}
.st-key-cy_days .aq-range i.in {background: rgba(53,208,200,.4);}
.st-key-cy_days .aq-range u {height: 20px; background: var(--ink);}
.st-key-cy_days .aq-range + .aq-muted {color: var(--ink); font-size: 16px; font-weight: 600;}
.stApp .st-key-cy_fcnotes {gap: 6px; padding: 18px var(--pad) 26px;
  border-top: 1px solid var(--line);}
.st-key-cy_fcnotes [data-testid="stCaptionContainer"] p {font-size: 15px; line-height: 1.55;
  max-width: 120ch;}
.st-key-cy_fc > [data-testid="stElementContainer"]:has([data-testid="stAlert"]) {
  padding: 0 var(--pad) 32px;}

/* ---------- hours, alerts, smoke ---------- */
.stApp .st-key-cy_more {padding: 52px var(--pad) 56px; gap: 56px;}
.st-key-cy_more [data-testid="stHorizontalBlock"] {gap: 48px 64px; flex-wrap: nowrap;}
.st-key-cy_more [data-testid="stColumn"] {flex: 1 1 0; width: auto; min-width: 0;}
.st-key-cy_more [data-testid="stColumn"] > [data-testid="stVerticalBlock"] {gap: 18px;}
.cy-facts {margin: 0;}
.cy-facts > div {display: flex; justify-content: space-between; align-items: baseline;
  gap: 6px 20px; padding: 13px 0; border-bottom: 1px solid var(--line); font-size: 16px;
  line-height: 1.5;}
.cy-facts dt {font-weight: 400; color: var(--ink-2);}
.cy-facts dd {margin: 0; font-weight: 600; color: var(--ink); text-align: end;}
.cy-facts dd.td-warn {color: var(--caution);}
.cy-facts dd b {font: 600 22px/1 var(--cond); margin-inline-end: 14px;
  font-variant-numeric: tabular-nums;}

/* ---------- smaller screens ---------- */
@media (max-width: 1180px) {
  .stApp .st-key-cy_head {padding-right: var(--pad);}
  .st-key-cy_trendhead {flex-direction: column; align-items: stretch;}
  .st-key-cy_trendhead > * {flex: none !important; height: auto !important;}
  .st-key-cy_more [data-testid="stHorizontalBlock"] {gap: 48px 40px;}
  .cy-about dl {grid-template-columns: repeat(2, minmax(0, 1fr));}
  .stApp .cy-now p.v {font-size: 88px;}
}
@media (max-width: 767px) {
  .stApp .st-key-cy_head {display: block; padding: 0;}
  .st-key-cy_head .td-head {padding: 16px var(--pad) 6px;}
  .st-key-cy_head > [data-testid="stElementContainer"] {width: 100% !important;
    padding: 6px var(--pad) 16px;}
  .st-key-cy_head [data-testid="stSelectbox"] > div:last-child {flex: 1 1 auto; width: auto;}
  .st-key-cy_now [data-testid="stHorizontalBlock"] {flex-direction: column;}
  .st-key-cy_now [data-testid="stColumn"] {width: 100% !important; flex: none;
    padding: 24px var(--pad) 26px;}
  .st-key-cy_now [data-testid="stColumn"] + [data-testid="stColumn"] {border: 0;
    border-top: 1px solid var(--line); background: var(--ground);}
  .stApp .cy-now p.v {font-size: 100px;}
  .stApp .cy-now p.lv {font-size: 22px;}
  .cy-now .n {margin-bottom: 14px;}
  .stApp .st-key-cy_fc {padding-top: 36px;}
  .st-key-cy_days > [data-testid="stLayoutWrapper"] + [data-testid="stLayoutWrapper"] {
    border-top: 1px solid var(--line);}
  .stApp :is(.st-key-cy_trend, .st-key-cy_more) {padding-block: 36px 40px;}
  .stApp .st-key-cy_about {padding-block: 30px 32px; border-top: 1px solid var(--line);}
  [data-testid="stLayoutWrapper"]:has(> .st-key-cy_period), .st-key-cy_period,
  .st-key-cy_period :is([data-testid="stElementContainer"], [data-testid="stButtonGroup"],
    [data-testid="stButtonGroup"] > div) {width: 100% !important; max-width: none;}
  .st-key-cy_period [data-testid="stButtonGroup"] button {flex: 1 1 0; padding: 0 2px;
    min-width: 0;}
  .st-key-cy_period [data-testid="stButtonGroup"] button p {font-size: 13.5px;
    overflow: visible; text-overflow: clip;}
  /* one fact per line: its name on one side, the value on the other */
  .cy-about dl {display: block; margin-top: 6px;}
  .cy-about dl > div {display: flex; flex-wrap: wrap; justify-content: space-between;
    align-items: baseline; gap: 0 16px; padding: 12px 0; border: 0;
    border-bottom: 1px solid var(--line);}
  .cy-about dd {margin: 0; font-size: 19px; text-align: end;}
  .cy-about dl p {flex-basis: 100%;}
  .stApp .st-key-cy_more {gap: 44px;}
  .st-key-cy_more [data-testid="stHorizontalBlock"] {flex-direction: column; gap: 44px;}
  .st-key-cy_more [data-testid="stColumn"] {width: 100% !important; flex: none;}
}
</style>
"""

# Urdu: right to left, and lines tall enough for Nastaliq
CSS_CITY_UR = """
<style>
.stApp :is(.cy-now p, .cy-do p, .cy-do h2, .cy-about h2, .cy-about dt, .cy-about dd, .cy-about p,
  .cy-facts dt, .cy-facts dd, .td-lv),
.stApp .st-key-cy_period [data-testid="stButtonGroup"] button p,
.stApp .st-key-cy_head [data-testid="stSelectbox"] :is(p, input, [data-baseweb="select"] div),
.stApp .st-key-cy_days :is(h3, .aq-date, div, span, i) {
  font-family: 'IBM Plex Sans', 'Noto Nastaliq Urdu', sans-serif;
}
:is(.st-key-cy_now, .st-key-cy_warn, .st-key-cy_about, .st-key-cy_trend, .st-key-cy_fc,
  .st-key-cy_more) {direction: rtl;}
@media (min-width: 768px) {.stApp .st-key-cy_head {padding-left: var(--pad); direction: rtl;}}
.cy-now .k, .stApp .cy-now p.src, .cy-about dt, .cy-facts > div, .stApp .cy-about p.td-small,
.stApp .cy-about dl p {line-height: 2.1;}
.stApp .cy-now p.v, .st-key-cy_days .aq-fc-main > b, .st-key-cy_days .aq-fc-other b,
.cy-facts dd b, .cy-do .who b {font-family: 'IBM Plex Sans Condensed', 'Noto Nastaliq Urdu',
  sans-serif !important;}
.stApp .cy-now p.lv {font-size: 20px; line-height: 2.1;}
.stApp .cy-now p.src {margin-top: 0;}
.cy-do h2, .cy-about h2 {font-size: 19px; line-height: 2;}
.stApp .cy-do p, .stApp .cy-do p.who {line-height: 2.15;}
.cy-about dd {font-size: 19px; line-height: 2;}
.st-key-cy_days h3 {font-size: 19px; line-height: 2.1;}
.st-key-cy_days :is(h3 .aq-date, .aq-prov, .aq-fc-made, .aq-fc-main, .aq-fc-other, .aq-muted) {
  line-height: 2.1;}
.st-key-cy_days .aq-prov {padding-block: 0;}
.st-key-cy_days .aq-fc-main > i {font-size: 21px; line-height: 2.1;}
.stApp .st-key-cy_period [data-testid="stButtonGroup"] button {
  border-inline: 1px solid var(--edge) !important;}
:is(.st-key-cy_warn, .st-key-cy_fcnotes) [data-testid="stAlertContainer"] p,
.st-key-cy_fcnotes [data-testid="stCaptionContainer"] p {line-height: 2.15;}
</style>
"""
