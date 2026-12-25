"""The everyday pages in the dark look, after Today and My city: only their own blocks (Health
advice: classes start with hl-). Colours, frame, menu, titles and source signs come from
theme_today.py, the introduction under the title from theme_expert.py; both are loaded before."""

# a warning sign as a drawing, in the sand of the site's warnings (%23 = #)
_SIGN = (
    "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' "
    "fill='none' stroke='%23eddcb4' stroke-width='1.8' stroke-linejoin='round' "
    "stroke-linecap='round'%3E%3Cpath d='M12 3.5L22 20.5H2zM12 10v5M12 17.8v.2'/%3E%3C/svg%3E\")"
)

CSS_PAGES = (
    """
<style>
[data-testid="stMarkdownContainer"]:has(> [class^="hl-"]) {margin-bottom: 0;}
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

/* ---------- smaller screens ---------- */
@media (min-width: 768px) and (max-width: 1180px) {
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
</style>
"""
