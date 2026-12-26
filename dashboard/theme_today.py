"""The dark look of the Today page: a second style sheet, loaded after theme.py and only on that
page, so every other page keeps its own. It changes the design tokens (style.DARK) and adds the
page's own blocks, whose classes start with td-.

Shapes say what kind of number something is, everywhere on the page: filled = measured by
sensors, half = partly estimated, empty circle or outlined bar = computer estimate, open diamond =
prediction. The six air level colours are used for PM2.5 and nothing else."""

from __future__ import annotations

from style import BAR, DARK, FIRE

_VARS = "".join(f"--{name}:{value};" for name, value in DARK.items())
COND = "'IBM Plex Sans Condensed','IBM Plex Sans','Arial Narrow',sans-serif"

CSS_TODAY = (
    "<style>:root{"
    + _VARS
    + f"--cond:{COND};--pad:32px;--fire:{FIRE};--bar:{BAR};"
    + "}</style>"
    + """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Condensed:wght@500;600&display=swap');

/* ---------- frame: edge to edge, bands instead of cards ---------- */
[data-testid="stApp"] {color: var(--ink); color-scheme: dark;}
[data-testid="stMainBlockContainer"] {max-width: none; padding: 0;}
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {gap: 0;}
[data-testid="stHeader"] {background: transparent; pointer-events: none;}
[data-testid="stHeader"] :is(button, a) {pointer-events: auto;}
[data-testid="stMarkdownContainer"]:has(> [class^="td-"]) {margin-bottom: 0;}
[data-testid="stMainBlockContainer"] a {color: var(--teal);}
[data-testid="stMainBlockContainer"] a:hover {color: #7fe8e1;}
[data-testid="stMain"] :is(button, a, input, summary, [role="radio"]):focus-visible {
  outline: 2px solid var(--teal) !important; outline-offset: 2px;
}
[data-testid="stMainBlockContainer"] :is(h1, h2, h3) {font-family: var(--cond); padding: 0;}

/* ---------- menu on the left ---------- */
[data-testid="stSidebar"] {
  background: var(--navy); border-right: 1px solid var(--line); width: 248px !important;
  min-width: 248px !important; max-width: 248px !important;
}
[data-testid="stSidebar"][aria-expanded="false"] {min-width: 0 !important; width: 0 !important;}
[data-testid="stSidebar"] > div:not([data-testid="stSidebarContent"]) {display: none;}
[data-testid="stSidebarContent"] {background: var(--navy); padding: 0;}
[data-testid="stSidebarContent"] > div {padding-inline: 0;}
[data-testid="stSidebarHeader"] {margin: 0; padding: 0 24px; height: 4.75rem;}
[data-testid="stSidebarNav"] {padding: 0;}
[data-testid="stSidebarNavItems"] {padding: 0; max-height: none;}
[data-testid="stSidebarNavItems"] li {margin: 0 0 4px;}
[data-testid="stSidebarNavLink"] {
  margin: 0; padding: 0 24px; min-height: 46px; gap: 14px; border-radius: 0;
  background: transparent; transition: background-color .15s;
}
[data-testid="stSidebarNavLink"] :is(p, span) {color: var(--ink-2); font-size: 16px;}
[data-testid="stSidebarHeader"] [data-testid="stSidebarLogo"] {height: 1.7rem;}
[data-testid="stSidebarNavLink"] [data-testid="stIconMaterial"] {font-size: 21px;
  color: var(--ink-3);}
[data-testid="stSidebarNavLink"]:hover {background: var(--navy-2);}
[data-testid="stSidebarNavLink"][aria-current="page"] {
  background: var(--teal-tint); box-shadow: inset 4px 0 0 var(--teal);
}
[data-testid="stSidebarNavLink"][aria-current="page"] :is(p, span) {
  color: var(--ink); font-weight: 600;
}
[data-testid="stSidebarNavLink"][aria-current="page"] [data-testid="stIconMaterial"] {
  color: var(--teal);
}
[data-testid="stNavSectionHeader"], [data-testid="stNavSectionHeader"] * {
  color: var(--ink-3) !important; font-size: 15px; font-weight: 400;
}
[data-testid="stNavSectionHeader"] {padding: 22px 24px 10px; margin: 16px 0 0;
  border-top: 1px solid var(--line);}

/* ---------- title row ---------- */
.td-head {
  display: flex; flex-wrap: wrap; align-items: center; gap: 4px 24px; min-height: 4.5rem;
  padding: 12px calc(14rem + var(--tools)) 12px var(--pad); box-sizing: border-box;
}
/* on wide screens it stays in view, so the language switch never floats over the content */
@media (min-width: 1181px) {
  [data-testid="stElementContainer"]:has(.td-head) {position: sticky; top: 0; z-index: 50;
    background: var(--ground); border-bottom: 1px solid var(--line);}
}
.td-title {scroll-margin-top: 5rem;}
.td-head h1 {margin: 0; font: 600 28px/1.2 var(--cond); color: var(--ink);}
.td-head p {margin: 0; color: var(--ink-2); font-size: 15px; line-height: 1.45;}
.td-head p + p {color: var(--ink-3); font-size: 14px;}
/* on the public site Streamlit puts two buttons of its own at the top right ("Fork" and the code on
   GitHub): the switch and the title rows make room. Phones have none, so there they are left out */
:root {--tools: 0rem;}
@media (min-width: 768px) {
  :root:has([data-testid="stToolbarActionButton"]) {--tools: 5.6rem;}
}
.st-key-lang_switch {top: 1.15rem; right: calc(4rem + var(--tools));}
.st-key-lang_switch [role="radiogroup"] {border-color: var(--edge);}
.st-key-lang_switch [role="radiogroup"] label p {color: var(--ink-2);}
.st-key-lang_switch label:has(input:checked) {background: var(--ink);}
.st-key-lang_switch label:has(input:checked) p {color: var(--ground) !important;}

/* ---------- smog and stale strips: a quiet band; the sign and the first words carry the warning,
   the figures are bright, the rest is ordinary text ---------- */
.st-key-smog_strip, .st-key-stale_strip {
  background: var(--caution-ground); border: 0; border-bottom: 1px solid var(--line);
  border-radius: 0; padding: 13px var(--pad);
}
.st-key-smog_strip p, .st-key-stale_strip p {color: var(--ink-2); font-size: 16px;
  line-height: 1.5;}
.st-key-smog_strip p strong {color: var(--ink);}
.st-key-smog_strip p strong:first-of-type, .st-key-stale_strip p strong,
.st-key-smog_strip [data-testid="stIconMaterial"],
.st-key-stale_strip [data-testid="stIconMaterial"] {color: var(--caution);}
.st-key-smog_strip a {background: transparent; border: 0; padding: 0; font-weight: 600;
  color: var(--teal); white-space: nowrap;}
.st-key-smog_strip a:hover {color: #7fe8e1;}

/* ---------- the map: the centre of the page ---------- */
[data-testid="stVerticalBlock"]:has(> [data-testid="stLayoutWrapper"] > .st-key-td_hero) {gap: 0;}
.stApp .st-key-td_hero {position: relative; gap: 0; background: var(--surface);}
.st-key-td_map {flex: none; height: clamp(600px, 56vw, 790px); position: relative;
  overflow: hidden;}
.st-key-td_map :is([data-testid="stElementContainer"], [data-testid="stFullScreenFrame"],
  [data-testid="stFullScreenFrame"] > div, [data-testid="stDeckGlJsonChart"]) {
  height: 100% !important;
}
[data-testid="stDeckGlJsonChart"] {border: 0; border-radius: 0; background: #06131f;}
/* the free basemap is grey: laid over navy it takes the colours of the page */
[data-testid="stDeckGlJsonChart"] :is(.mapboxgl-map, .maplibregl-map) canvas {
  mix-blend-mode: screen; filter: contrast(1.25) brightness(1.02);
}
[data-testid="stDeckGlJsonChart"] :is(.mapboxgl-map, .maplibregl-map) {background: #081a2a;}
/* zoom buttons and credits stand clear of the panels */
.st-key-td_map [data-testid="stDeckGlJsonChartZoomButton"] {top: 78px; right: 62px; left: auto;}
.st-key-td_map [data-testid="stDeckGlJsonChartZoomButton"] > div {inset: 0 auto auto 0 !important;}
.st-key-td_map .mapboxgl-ctrl-bottom-right {right: auto; left: 0;}
.st-key-td_map .mapboxgl-ctrl-group {background: rgba(7,17,28,.93); border: 1px solid var(--edge);
  border-radius: 0; box-shadow: none;}
/* the icons are black drawings: the light button is turned over as a whole */
.st-key-td_map .mapboxgl-ctrl-group button {width: 36px; height: 36px;
  background-color: #f0e9e0; filter: invert(1);}
.st-key-td_map .mapboxgl-ctrl-group button:hover {background-color: #e2d3c4;}
.st-key-td_map .mapboxgl-ctrl-group button + button {border-top: 1px solid #cab0a0;}
.st-key-td_map .mapboxgl-ctrl-attrib {background: rgba(7,17,28,.7) !important; font-size: 12px;
  color: var(--ink-3);}
.st-key-td_map .mapboxgl-ctrl-attrib a {color: var(--ink-2);}
.st-key-td_map .mapboxgl-ctrl-attrib-button {filter: invert(1);}
.st-key-td_map [data-testid="stElementToolbar"] {top: 164px; right: 24px;}
.st-key-td_map [data-testid="stElementToolbarButtonContainer"] {background: rgba(7,17,28,.93);
  border: 1px solid var(--edge); border-radius: 0; color: var(--ink);}
[data-testid="stLayoutWrapper"]:has(> .st-key-td_sum) {
  position: absolute; left: 0; top: 0; width: 350px; z-index: 3; pointer-events: none;
}
.st-key-td_sum {padding: 24px var(--pad); position: relative;}
[data-testid="stLayoutWrapper"]:has(> .st-key-td_sum)::before {
  content: ""; position: absolute; inset: 0 -90px -70px 0;
  background: radial-gradient(ellipse at 0 0, rgba(7,17,28,.94) 45%, rgba(7,17,28,0) 72%);
}
[data-testid="stLayoutWrapper"]:has(> .st-key-td_mode) {
  position: absolute; right: 24px; top: 20px; width: auto; z-index: 4;
}
[data-testid="stLayoutWrapper"]:has(> .st-key-td_sel) {
  position: absolute; right: 24px; bottom: 24px; width: 352px; z-index: 3;
}
.st-key-td_sel {
  background: rgba(7,17,28,.93); border: 1px solid var(--edge); padding: 16px 20px 14px; gap: 0;
}
.td-sum .td-n {margin: 0; font: 600 76px/.95 var(--cond); font-variant-numeric: tabular-nums;}
.td-sum .td-n small {font-size: 34px; font-weight: 500; color: var(--ink-2);}
.td-sum .td-say {margin: 12px 0 20px; font-size: 19px; line-height: 1.35; color: var(--ink);}
.td-cells {display: flex; gap: 2px; direction: ltr;}
.td-cells i {flex: 1 1 0; height: 16px; box-sizing: border-box; border: 2px solid var(--c);}
.td-cells .s {background: var(--c);}
.td-cells .m {background: linear-gradient(0deg, var(--c) 50%, transparent 50%);}
.td-counts {list-style: none; margin: 14px 0 0 !important; padding: 0 !important; display: grid;
  gap: 5px;}
.td-counts li {margin: 0 !important; padding: 0; font-size: 16px; line-height: 1.5;
  color: var(--ink-2); display: flex; gap: 8px; align-items: center;}
.td-counts b {color: var(--ink); font-weight: 600; min-width: 1.3em; text-align: end;
  font-variant-numeric: tabular-nums;}
.td-sq {flex: none; display: inline-block; width: 15px; height: 15px; background: var(--c);}
.td-bar {flex: none; display: inline-block; width: 22px; height: 10px; background: var(--c);}
/* what kind of number: the same four shapes as on the map */
.td-mk {flex: none; display: inline-block; box-sizing: border-box; width: 14px; height: 14px;
  border-radius: 50%; border: 2.5px solid var(--ink-2);}
.td-mk.s {background: var(--ink-2);}
.td-mk.m {background: linear-gradient(90deg, var(--ink-2) 50%, transparent 50%);}
.td-mk.p {border-radius: 0; transform: rotate(45deg); width: 12px; height: 12px; margin: 0 2px;}
.td-mk.n {border-style: dotted;}
.td-warn {color: var(--caution);}

/* buttons that switch what is shown: one joined row, the chosen one light */
.st-key-td_hero [data-testid="stButtonGroup"] > div,
.st-key-td_filter [data-testid="stButtonGroup"] > div {gap: 0; flex-wrap: nowrap;}
:is(.st-key-td_hero, .st-key-td_filter) [data-testid="stButtonGroup"] button {
  height: 46px; padding: 0 16px; border: 1px solid var(--edge); border-radius: 0;
  margin: 0 0 0 -1px;
  background: rgba(7,17,28,.93); color: var(--ink-2); transition: background-color .15s;
}
:is(.st-key-td_hero, .st-key-td_filter) [data-testid="stButtonGroup"] button p {
  font-size: 15px; font-weight: 600; color: inherit; white-space: nowrap;
}
:is(.st-key-td_hero, .st-key-td_filter) [data-testid="stButtonGroup"] button:hover {
  background: var(--sunk); color: var(--ink);
}
:is(.st-key-td_hero, .st-key-td_filter) [data-testid="stButtonGroup"]
  button:is([aria-checked="true"], [data-selected="true"], [kind$="Active"]) {
  background: var(--ink); color: var(--ground); border-color: var(--ink);
}

/* the open city list; it hangs outside the page's own container */
[data-testid="stSelectboxVirtualDropdown"] {background: var(--surface) !important;
  border: 1px solid var(--edge) !important; border-radius: 0 !important;}
[data-testid="stSelectboxVirtualDropdown"] [role="option"] {color: var(--ink) !important;}
[data-testid="stSelectboxVirtualDropdown"] [role="option"] * {color: inherit !important;}
[data-testid="stSelectboxVirtualDropdown"] [role="option"]:is(:hover, [aria-selected="true"],
  [data-focused="true"], [data-highlighted="true"]) {background: var(--navy) !important;}

/* the chosen city */
.st-key-td_sel [data-testid="stSelectbox"] [role="group"],
.st-key-td_sel [data-testid="stSelectbox"] [data-baseweb="select"] > div {
  background: transparent !important; border: 0; box-shadow: none; padding: 0; min-height: 40px;
}
.st-key-td_sel [data-testid="stSelectbox"] :is(input, [data-baseweb="select"] div) {
  font: 600 24px/1.3 var(--cond); color: var(--ink) !important; background: transparent;
  -webkit-text-fill-color: var(--ink); cursor: pointer;
}
.st-key-td_sel [data-testid="stSelectbox"] {border-bottom: 1px solid var(--line);}
.st-key-td_sel [data-testid="stSelectbox"] svg {color: var(--teal); fill: currentColor;}
.td-sel p {margin: 0; font-size: 16px; line-height: 1.5; color: var(--ink-2);}
.td-sel .where {font-size: 15px; color: var(--ink-3); margin-top: 10px;}
.td-sel .v {margin: 6px 0 0; font: 600 56px/1.05 var(--cond); color: var(--ink);
  font-variant-numeric: tabular-nums;}
.td-sel .v small {font: 400 16px 'IBM Plex Sans', sans-serif; color: var(--ink-2);}
.td-sel .lv {display: flex; align-items: center; gap: 8px; margin: 10px 0; font-size: 18px;
  font-weight: 600; color: var(--ink);}
.td-sel .src {display: flex; align-items: baseline; gap: 8px;}
.td-sel p + p.when {margin-top: 4px; font-size: 15px;}
.st-key-td_open button, .st-key-td_more button {
  background: transparent; border: 0; padding: 0; min-height: 44px; color: var(--teal);
}
.st-key-td_open button p {font-weight: 600; font-size: 16px; color: var(--teal);}
.st-key-td_open button:hover p {color: #7fe8e1; text-decoration: underline;}

/* the key under the map */
.td-key {display: flex; flex-wrap: wrap; gap: 8px 32px; padding: 16px var(--pad);
  border-top: 1px solid var(--line); font-size: 15px; line-height: 1.6; color: var(--ink-2);}
.td-key > div {display: flex; flex-wrap: wrap; gap: 8px 16px;}
.td-key > div + div {gap: 8px 24px;}
.td-key span {display: inline-flex; align-items: center; gap: 8px;}
.td-kpi .n, .td-sel p, .td-title p {text-wrap: pretty;}
.td-key bdi {color: var(--ink-3); font-variant-numeric: tabular-nums;}
.td-key .td-bar {height: 11px;}

/* ---------- key figures: one band with dividers ---------- */
.td-kpi {display: flex; flex-wrap: wrap; border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line); overflow: hidden;}
.td-kpi > div {flex: 1 1 200px; padding: 28px 28px 30px var(--pad);
  box-shadow: -1px 0 0 var(--line), 0 -1px 0 var(--line);}
.td-kpi .k {font-size: 16px; line-height: 1.4; color: var(--ink-2);}
.td-kpi .v {margin-top: 10px; font: 600 34px/1.1 var(--cond); color: var(--ink);
  font-variant-numeric: tabular-nums;}
.td-kpi .v small {font-size: 17px; font-weight: 400;}
.td-kpi .n {margin-top: 10px; font-size: 15px; line-height: 1.5; color: var(--ink-2);
  display: flex; flex-wrap: wrap; align-items: center; gap: 2px 14px;}
.td-kpi .n span {display: inline-flex; align-items: center; gap: 7px;}
.stApp p.td-what {margin: 0; padding: 28px var(--pad) 0; font-size: 17px; line-height: 1.55;
  color: var(--ink-2); max-width: 84ch; box-sizing: content-box;}
.td-what b {color: var(--ink); font-weight: 600;}

/* ---------- sections ---------- */
.td-title h2 {margin: 0; font: 600 28px/1.2 var(--cond); color: var(--ink);}
.td-title p {margin: 8px 0 0; font-size: 16px; line-height: 1.5; color: var(--ink-2);
  max-width: 80ch;}
.td-sr {position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%);
  white-space: nowrap;}
/* one subject per band, with air around it; every second band is a little lighter */
:is(.st-key-td_monitor, .st-key-td_month, .st-key-td_alerts, .st-key-td_fc,
  .st-key-td_more_info) {padding: 52px var(--pad) 56px; gap: 22px;}
:is(.st-key-td_month, .st-key-td_fc) {background: var(--surface);
  border-block: 1px solid var(--line);}
.st-key-td_more_info {padding-block: 40px; gap: 12px;}
.st-key-td_monhead {align-items: end; justify-content: space-between; gap: 12px 24px;}

/* ---------- city monitor ---------- */
.stApp .st-key-td_rows {gap: 0;}
.st-key-td_rows [data-testid="stVerticalBlock"] {gap: 0;}
.td-row {
  display: grid; align-items: center; gap: 0 26px; min-height: 52px; padding: 0 10px;
  grid-template-columns: minmax(178px, 1.3fr) 62px 74px minmax(170px, 1.5fr)
    minmax(238px, 1.5fr) minmax(190px, 1.2fr);
  font-size: 16px; line-height: 1.4; color: var(--ink-2);
}
.td-row.h {min-height: 34px; font-size: 15px; color: var(--ink-3); align-items: end;
  padding-bottom: 9px; border-bottom: 1px solid var(--edge);}
/* the cities of one air level stand together under its name */
.td-grp {display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px;
  padding: 26px 10px 10px; border-bottom: 1px solid var(--edge); font-size: 15px;
  color: var(--ink-3);}
.td-grp h3 {margin: 0; font: 600 19px/1.3 var(--cond); color: var(--ink);}
.td-grp > span {margin-inline-start: auto;}
.td-grp h3 [data-testid="stHeaderActionElements"] {display: none;}
.td-row .who {font-weight: 600; font-size: 17px; color: var(--ink); display: flex;
  align-items: center; gap: 12px;}
.td-row .pm {font: 600 25px/1 var(--cond); color: var(--ink); text-align: end;
  font-variant-numeric: tabular-nums;}
.td-row .wk {text-align: end; font-variant-numeric: tabular-nums;}
.td-row .src {display: flex; align-items: center; gap: 10px;}
.td-row.h :is(.pm, .who) {font: inherit; color: inherit;}
.td-30 {display: flex; align-items: flex-end; gap: 2px; height: 34px; direction: ltr;}
.td-30 i {flex: 1 1 0; box-sizing: border-box; border: 1.5px solid var(--c); min-width: 0;}
.td-30 .s {background: var(--c);}
.td-30 .m {background: linear-gradient(0deg, var(--c) 50%, transparent 50%);}
[class*="st-key-row_mon"]:hover {background: var(--sunk);}
[class*="st-key-row_mon"]:hover .who {color: var(--teal);}
.st-key-td_more, .st-key-td_more [data-testid="stButton"] {width: 100% !important;}
.st-key-td_more button {width: 100%; border: 1px solid var(--edge); border-radius: 4px;
  margin-top: 12px;}
.st-key-td_more button p {color: var(--teal); font-weight: 600; font-size: 16px;}

/* ---------- alert monitor and forecasts ---------- */
.st-key-td_fc [data-testid="stHorizontalBlock"] {gap: 28px 56px; flex-wrap: wrap;}
.st-key-td_fc [data-testid="stColumn"] {width: auto; min-width: min(320px, 100%);}
.st-key-td_fc [data-testid="stColumn"]:first-child {flex: 5 1 520px;}
.st-key-td_fc [data-testid="stColumn"]:last-child {flex: 3 1 320px;}
.st-key-td_fc [data-testid="stColumn"] [data-testid="stVerticalBlock"] {gap: 22px;}
.st-key-td_alerts [data-testid="stPageLink"] a {padding: 0; min-height: 44px;
  background: transparent;}
.st-key-td_alerts [data-testid="stPageLink"] :is(p, span) {color: var(--teal); font-weight: 600;
  font-size: 16px;}
.td-days {display: grid; grid-template-columns: 1fr 1fr; gap: 32px 72px;}
.td-days h3 {margin: 0 0 8px; font: 600 18px/1.4 'IBM Plex Sans', sans-serif; color: var(--ink);}
.td-days .of {margin: 0 0 18px; font: 600 42px/1 var(--cond); color: var(--ink);}
.td-days .of small {font: 400 17px 'IBM Plex Sans', sans-serif; color: var(--ink-2);}
.td-al {display: grid; grid-template-columns: 15px minmax(0, 1fr) auto; gap: 3px 14px;
  align-items: center; padding: 12px 0; border-top: 1px solid var(--line); font-size: 17px;
  color: var(--ink);}
.td-al span:not(.by) {font-weight: 600;}
.td-al b {font: 600 25px/1 var(--cond); font-variant-numeric: tabular-nums;}
.td-al .by {grid-column: 2 / 4; font-size: 15px; line-height: 1.45; color: var(--ink-2);}
.td-al .by.td-warn {color: var(--caution);}
.td-held {border-inline-start: 2px solid var(--caution); padding: 2px 0 2px 14px;
  padding-inline: 16px 0; font-size: 16px; line-height: 1.5; color: var(--ink-2);}
.td-held b {color: var(--caution); font-weight: 600;}
.stApp p.td-small {font-size: 15px; line-height: 1.55; color: var(--ink-3); margin: 0;
  max-width: 90ch;}
.td-key.in {border: 0; padding: 0;}
.td-rng {display: inline-block; width: 26px; height: 11px; background: rgba(53,208,200,.4);}
[data-testid="stVegaLiteChart"] {background: transparent; border: 0;}
#vg-tooltip-element {background: #13293d !important; border: 1px solid var(--edge) !important;
  color: var(--ink) !important;}
#vg-tooltip-element td {color: var(--ink) !important;}
#vg-tooltip-element td.key {color: var(--ink-2) !important;}

/* ---------- Streamlit's own parts on dark ---------- */
[data-testid="stExpander"] details {background: transparent; border: 1px solid var(--line);
  border-radius: 4px;}
[data-testid="stExpander"] summary {color: var(--ink); background: transparent !important;}
[data-testid="stExpander"] summary:hover {color: var(--teal);}
[data-testid="stExpander"] :is(p, li, strong) {color: var(--ink);}
[data-testid="stExpander"] summary p {font-size: 16px;}
[data-testid="stExpander"] summary {min-height: 52px;}
/* the table is drawn by Streamlit in the light theme of the site: turned over for this page */
[data-testid="stDataFrame"] {filter: invert(.95) hue-rotate(180deg);
  mix-blend-mode: screen;}
[data-testid="stAlertContainer"] {background: var(--sunk); border-color: var(--edge);}
[data-testid="stAlertContainer"] p {color: var(--ink);}
[data-testid="stCaptionContainer"] p {color: var(--ink-3); max-width: none; font-size: 14px;}
.aq-foot {margin: 0; padding: 0;}
[data-testid="stElementContainer"]:has(.aq-foot) + [data-testid="stElementContainer"] {
  padding: 16px var(--pad) 28px;
}

/* ---------- smaller screens: the menu becomes a row, the panels leave the map ---------- */
@media (max-width: 1180px) {
  [data-testid="stLayoutWrapper"]:has(> :is(.st-key-td_sum, .st-key-td_mode, .st-key-td_sel)) {
    position: static; width: 100%; pointer-events: auto;
  }
  [data-testid="stLayoutWrapper"]:has(> .st-key-td_sum)::before {display: none;}
  .st-key-td_map {height: 740px;}
  .st-key-td_map [data-testid="stDeckGlJsonChartZoomButton"] {top: 12px; right: 50px;}
  .st-key-td_map [data-testid="stElementToolbar"] {top: 96px; right: 16px;}
  .st-key-td_sum {padding: 22px var(--pad) 20px;}
  .td-sum {display: grid; grid-template-columns: minmax(0, 4fr) minmax(0, 5fr); gap: 0 40px;
    align-items: center;}
  .td-sum .td-say {margin-bottom: 0;}
  .td-kpi > div {flex: 1 1 45%; padding-block: 22px 24px;}
  .td-counts {grid-template-columns: 1fr 1fr;}
  .st-key-td_sel {border: 0; border-top: 1px solid var(--edge); background: var(--sunk);
    padding: 14px var(--pad);}
  .st-key-td_mode :is([data-testid="stElementContainer"], [data-testid="stButtonGroup"],
    [data-testid="stButtonGroup"] > div) {width: 100% !important; max-width: none;}
  .st-key-td_mode [data-testid="stButtonGroup"] button {flex: 1 1 0; border-inline-width: 0;}
  /* two lines per city instead of a table wider than the screen */
  .td-row {grid-template-columns: minmax(0, 1.5fr) minmax(0, 1.2fr) 64px 128px; padding: 13px 4px;
    grid-template-areas: "who bars pm wk" "src bars when when"; gap: 6px 20px;}
  .td-row .who {grid-area: who;} .td-row .pm {grid-area: pm;} .td-row .wk {grid-area: wk;}
  .td-row .bars {grid-area: bars;} .td-grp {padding-inline: 4px;}
  .td-row .src {grid-area: src;} .td-row .when {grid-area: when; text-align: end;}
  .td-row.h {display: none;}
  .td-row .wk::before {content: attr(data-k) " "; display: block; font-size: 14px;
    color: var(--ink-3);}
}
@media (min-width: 768px) and (max-width: 1180px) {
  [data-testid="stSidebar"], [data-testid="stExpandSidebarButton"] {display: none;}
  [data-testid="stLayoutWrapper"]:has(> .st-key-mobile_nav) {display: block; order: -1;}
  .st-key-mobile_nav {display: flex; flex-flow: row wrap; gap: 0; padding: 4px 14px;
    background: var(--navy); border-bottom: 1px solid var(--line);}
  .st-key-mobile_nav > div {flex: 0 0 auto; width: auto !important;}
  .st-key-mobile_nav a {padding: 0 13px; min-height: 44px; border-radius: 0;
    background: transparent;}
  /* room for the language switch, right in Urdu too */
  .st-key-mobile_nav {padding-right: calc(13rem + var(--tools));}
  .st-key-mobile_nav a span[data-testid="stIconMaterial"] {color: var(--ink-3); font-size: 18px;}
  .st-key-lang_switch {position: absolute; top: .75rem;}
  .td-head {padding-right: var(--pad);}
}
.st-key-mobile_nav a p {color: var(--ink-2); font-size: 16px;}
.st-key-mobile_nav a:hover {background: var(--sunk);}
.st-key-mobile_nav a[aria-current="page"] {background: var(--teal-tint);
  box-shadow: inset 0 -3px 0 var(--teal);}
.st-key-mobile_nav a[aria-current="page"] p {color: var(--ink); font-weight: 600;}

/* ---------- phones ---------- */
@media (max-width: 767px) {
  :root {--pad: 18px;}
  [data-testid="stMainBlockContainer"] {padding: 3.6rem 0 0;}
  [data-testid="stHeader"] {background: var(--navy); border-bottom: 1px solid var(--line);
    pointer-events: auto;}
  [data-testid="stSidebar"] {width: 280px !important; min-width: 280px !important;
    max-width: 280px !important;}
  [data-testid="stSidebar"][aria-expanded="false"] {width: 0 !important; min-width: 0 !important;}
  [data-testid="stSidebarNavLink"] {min-height: 50px;}
  [data-testid="stSidebarNavLink"] :is(p, span) {font-size: 17px;}
  .st-key-lang_switch {top: .65rem; right: .9rem;}
  [data-testid="stToolbarActions"] {display: none;}
  /* the button that opens the menu looks like one, and stands first */
  [data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"] {font-size: 0;}
  [data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"]::before {
    content: "menu"; font-size: 26px;
  }
  .st-key-mobile_nav {margin: 0; width: 100%; background: var(--navy);}
  .td-head {padding: 16px var(--pad) 14px; min-height: 0; display: block;}
  .td-head h1 {font-size: 25px;}
  .td-head p {margin-top: 6px;}
  .st-key-smog_strip p {font-size: 16px;}
  .st-key-td_sum {padding: 18px var(--pad);}
  .td-sum {display: block;}
  .td-top {display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 14px;
    align-items: center;}
  .td-sum .td-n {font-size: 64px; white-space: nowrap;}
  .td-sum .td-n small {font-size: 24px;}
  .td-sum .td-say {margin: 0; font-size: 17px;}
  .td-cells {margin-top: 14px;}
  .td-counts {grid-template-columns: 1fr; gap: 6px;}
  .st-key-td_map {height: 390px;}
  .st-key-td_mode [data-testid="stButtonGroup"] button {padding: 0 6px;}
  .td-key {padding-block: 18px;}
  .td-key:not(.in) > div:first-child {display: grid; width: 100%; gap: 9px;}
  .td-key:not(.in) > div:first-child bdi {margin-inline-start: auto; color: var(--ink-2);}
  /* one figure per line: label and note on one side, the number on the other */
  .td-kpi > div {flex: 1 1 100%; padding: 18px var(--pad); display: grid; gap: 4px 16px;
    grid-template-columns: minmax(0, 1fr) auto; align-items: center;}
  .td-kpi .v {font-size: 28px; margin: 0; grid-area: 1 / 2;}
  .td-kpi .n {margin: 0; grid-column: 1 / 3;}
  .td-title h2 {font-size: 25px;}
  :is(.st-key-td_monitor, .st-key-td_month, .st-key-td_alerts, .st-key-td_fc,
    .st-key-td_more_info) {padding-block: 36px 40px; gap: 18px;}
  /* bars 4 px wide: thinner ones close up, and an estimate would look like a measurement */
  .td-row {grid-template-columns: minmax(0, 1fr) 149px; gap: 8px 14px; padding: 14px 0;
    grid-template-areas: "who pm" "src bars";}
  .td-grp {padding: 22px 0 10px;}
  .td-row .who {font-size: 18px;}
  .td-row .td-30 {gap: 1px;}
  .td-row .td-30 i {flex: 0 0 4px; box-sizing: border-box;}
  .st-key-td_monhead {flex-direction: column; align-items: stretch;}
  .st-key-td_monhead > * {flex: none !important; height: auto !important;}
  .td-row .pm {font-size: 30px;}
  .td-row :is(.wk, .when) {display: none;}
  .td-row .src {font-size: 15px;}
  .td-days {grid-template-columns: minmax(0, 1fr);}
}
</style>
"""
)

# Urdu: right to left, and lines tall enough for Nastaliq
CSS_TODAY_UR = """
<style>
.stApp :is(.td-head p, .td-head h1, .td-title p, .td-title h2, .td-n small, .td-say, .td-counts li,
  .td-sel p, .td-key, .td-kpi .k, .td-kpi .n, .td-kpi .v, .td-what, .td-row span, .td-days h3,
  .td-days .of small, .td-al span, .td-held, .td-small, .td-grp h3, .td-grp span),
.stApp :is(.st-key-td_hero, .st-key-td_filter) [data-testid="stButtonGroup"] button p,
.stApp .st-key-td_sel [data-testid="stSelectbox"] :is(input, [data-baseweb="select"] div),
.stApp [data-testid="stSidebarNavLink"] p, .stApp [data-testid="stNavSectionHeader"] * {
  font-family: 'IBM Plex Sans', 'Noto Nastaliq Urdu', sans-serif;
}
:is(.st-key-td_hero, .st-key-td_monitor, .st-key-td_month, .st-key-td_alerts, .st-key-td_fc) {
  direction: rtl;
}
.td-head {direction: rtl; padding: 8px calc(14rem + var(--tools)) 8px var(--pad);}
.td-head h1 {font-size: 25px; line-height: 2;}
.stApp .td-head p {line-height: 1.95;}
.stApp p.td-what, .stApp p.td-small {line-height: 2.1;}
.stApp :is(.st-key-td_hero, .st-key-td_filter) [data-testid="stButtonGroup"] button {
  border-inline: 1px solid var(--edge) !important;}
.td-title h2 {font-size: 24px; line-height: 2;}
.td-grp h3 {font-size: 18px; line-height: 2;}
.st-key-smog_strip p {line-height: 2.1;}
.td-title p, .td-counts li, .td-sel p, .td-key, .td-kpi .k, .td-kpi .n, .td-what,
.td-al .by, .td-held, .td-small, .td-days h3, .td-grp span {line-height: 2.1;}
.td-counts {gap: 0;}
.td-sum .td-n {line-height: 1.35;}
.td-sum .td-n small {font-size: 25px;}
.td-sum .td-say {font-size: 18px; margin: 0 0 12px; line-height: 2;}
.td-kpi .v {font-size: 30px; line-height: 1.7; margin-top: 0;}
.td-row {min-height: 60px;}
.td-row span {line-height: 2;}
.td-row .pm, .td-al b {font-family: 'IBM Plex Sans Condensed', sans-serif; line-height: 1.2;}
/* the panels stay where they are: they stand on the empty parts of the map, which does not turn */
[data-testid="stSidebarNavLink"] {direction: rtl;}
[data-testid="stSidebarNavLink"][aria-current="page"] {box-shadow: inset -4px 0 0 var(--teal);}
[data-testid="stNavSectionHeader"] {direction: rtl;}
@media (max-width: 1180px) {.td-head {padding: 8px var(--pad);}}
@media (max-width: 767px) {
  .td-head {padding: 14px var(--pad) 10px;} .td-head p {margin-top: 0;}
  /* the range is a left-to-right island: its free side is the other one */
  .td-key:not(.in) > div:first-child bdi {margin-inline: 0 auto;}
}
</style>
"""
