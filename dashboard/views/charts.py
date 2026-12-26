"""The charts of the city, Compare and Smoke pages, in the dark look.

Marks say what a number is: filled dot or bar = sensors, half dot = partly estimated, empty dot or
outlined bar = computer estimate, open diamond = our prediction. Colour is the air level and
nothing else. A day or hour without data stays an empty place; no line is drawn across it."""

from __future__ import annotations

import json

import altair as alt
import pandas as pd
import provenance as pv
from components import MONTHS_EN
from dark import SHAPE, colour
from i18n import MONTHS_UR
from style import CAMS_LINE, CATEGORIES, DARK, DARK_COLORS, FIRE, HEAT
from ui import cat_name, day_label, ltr, pm_fmt, prov_label, t, ur

HALF_DOT = "M0,-1A1,1,0,0,0,0,1Z"  # the left half of a circle
TEXT = 14


def short_day(day, year: bool = False) -> str:
    """'23 Dec', or 'Dec 2025' on long time axes."""
    d = pd.Timestamp(day)
    month = (MONTHS_UR if ur() else MONTHS_EN)[d.month - 1]
    return f"{month} {d.year}" if year else f"{d.day} {month}"


def named_axis(labels: dict, **kw) -> alt.Axis:
    """An axis on positions (0, 1, 2...) that shows our own words at some of them."""
    names = json.dumps(
        {f"{k:g}" if k == int(k) else str(k): v for k, v in labels.items()}, ensure_ascii=False
    )
    return alt.Axis(
        values=list(labels), labelExpr=f"({names})[datum.value]", labelAngle=0, title=None, **kw
    )


def _day_ticks(days: pd.Series, phone: bool) -> dict:
    """Which past days get a date under the chart: at most 8 (3 on a phone), counted back from
    the newest, starting with the newest day itself."""
    n, year = len(days), len(days) > 366
    step = max(1, -(-n // (3 if phone else 8)))
    return {i: short_day(days.iloc[i], year) for i in range(n - 1, -1, -step)}


def pm_timeline(d: pd.DataFrame, start, end, ahead: pd.DataFrame, phone: bool) -> alt.LayerChart:
    """One city's days up to `end`, then the days ahead in a zone of their own.

    `d`: its rows of city_daily. `ahead`: one row per coming day with day, pm, lo, hi, own
    (True = our prediction, False = only the raw computer estimate) and cams (that estimate).
    The days ahead stand further apart than the past ones, so that ranges and values can be
    read; the zone is shaded, named, and every day in it has its date."""
    pts = pv.trend_points(d, start, end)  # every day; missing days stay empty
    pts = pts.merge(d[["local_date", "pm25_mean"]], on="local_date", how="left")
    n, k = len(pts), len(ahead)
    part = k * (0.11 if phone else 0.07)  # of the width, for the days ahead
    slot = (n * part / (1 - part)) / k if k else 0
    zone, far = n - 0.5 + slot * 0.2, n - 0.5 + slot * (k + 0.2)
    pts["at"] = range(n)
    pts["said"] = pts["local_date"].map(day_label)
    pts["kind"] = pts["pm25_provenance"].map(prov_label)
    pts["now"] = pts["pm25_best_mean"].map(pm_fmt)
    pts["model"] = pts["pm25_mean"].map(pm_fmt)
    pts["c"] = pts["pm25_best_mean"].map(colour)
    pts["shape"] = pts["pm25_provenance"].map(SHAPE)
    pts["f"] = [c if s == "s" else DARK["ground"] for c, s in zip(pts["c"], pts["shape"],
                                                                 strict=True)]  # fmt: skip
    ahead = ahead.reset_index(drop=True)
    ahead["at"] = [round(zone + slot * (i + 0.5), 3) for i in range(k)]

    highest = pd.concat([pts["pm25_best_mean"], pts["pm25_mean"], ahead["pm"], ahead["hi"]])
    top = max(60.0, float(pd.to_numeric(highest).max()) * 1.24)  # room for the words above
    left = -0.5 - n * (0.05 if phone else 0.018)  # the strip of air levels stands here
    ticks = _day_ticks(pts["local_date"], phone)
    if k:
        ticks.pop(n - 1)  # its date would touch the first day ahead on narrow screens
    for a, day in zip(ahead["at"], pd.to_datetime(ahead["day"]), strict=True):
        ticks[a] = str(day.day) if phone else short_day(day)
    x = alt.X(
        "at:Q",
        scale=alt.Scale(domain=[left, far if k else n - 0.5], nice=False, zero=False),
        axis=named_axis(ticks, grid=False, ticks=False, labelOverlap=False, domain=False),
    )
    y = alt.Y(
        "pm25_best_mean:Q",
        title="PM2.5, µg/m³",
        scale=alt.Scale(domain=[0, top], nice=False),
        axis=alt.Axis(tickCount=5, domain=False, ticks=False),
    )
    many = n > 180
    layers = []
    if k:
        box = pd.DataFrame({"a": [zone], "b": [far], "u": [t("ch_ahead")], "p": [t("ch_past")]})
        words = alt.Chart(box).encode(y=alt.value(16))
        layers += [
            alt.Chart(box).mark_rect(color=DARK["sunk"]).encode(x="a:Q", x2="b:Q"),
            words.mark_text(align="right", dx=-9, fontSize=TEXT, color=DARK["ink-2"]).encode(
                x="a:Q", text="p:N"
            ),
            words.mark_text(
                align="left", dx=9, fontSize=TEXT, color=DARK["teal"], fontWeight=600
            ).encode(x="a:Q", text="u:N"),
        ]
    levels = pd.DataFrame(
        [{"lo": c[2], "hi": min(up, top), "c": DARK_COLORS[i], "a": left}
         for i, (c, up) in enumerate(zip(CATEGORIES, [*[c[2] for c in CATEGORIES[1:]], top],
                                         strict=True)) if c[2] < top]
    )  # fmt: skip
    past = alt.Chart(pts).encode(x=x, y=y)
    dots = past.transform_filter("isValid(datum.pm25_best_mean)")
    size = 12 if many else (30 if n > 90 else (52 if n > 30 else 80))
    layers += [
        alt.Chart(levels)
        .mark_rect(xOffset=0, x2Offset=6, stroke=DARK["ground"], strokeWidth=1)
        .encode(x="a:Q", x2="a", y="lo:Q", y2="hi:Q", color=alt.Color("c:N", scale=None)),
        # invalid=None: an empty day breaks the line instead of being bridged
        past.mark_line(
            invalid=None, color=CAMS_LINE, strokeDash=[5, 4], strokeWidth=1 if many else 1.5
        ).encode(y="pm25_mean:Q"),
        past.mark_line(invalid=None, color=DARK["ink-2"], strokeWidth=1.2 if many else 2),
        dots.mark_circle(size=size, opacity=1, strokeWidth=1.2 if many else 1.8).encode(
            fill=alt.Fill("f:N", scale=None), stroke=alt.Stroke("c:N", scale=None)
        ),
        dots.transform_filter("datum.shape == 'm'")
        .mark_point(shape=HALF_DOT, size=size, filled=True, opacity=1, strokeWidth=0)
        .encode(fill=alt.Fill("c:N", scale=None)),
    ]
    return alt.layer(*layers, *_days_ahead(ahead, x, phone), _hover(pts, ahead, x)).properties(
        height=300 if phone else 380
    )


def _hover(pts: pd.DataFrame, ahead: pd.DataFrame, x: alt.X) -> alt.Chart:
    """Pointing anywhere names the nearest day and says what its number is; a coming day says that
    it is a prediction (with its range) or an uncorrected computer estimate."""
    coming = pd.DataFrame(
        {
            "at": ahead["at"],
            "said": [day_label(pd.Timestamp(day)) for day in ahead["day"]],
            "now": ahead["pm"].map(pm_fmt),
            "kind": [t("tag_forecast") if own else t("fc_cams_raw") for own in ahead["own"]],
            "range": [
                ltr(f"{pm_fmt(lo)}–{pm_fmt(hi)}") if pd.notna(lo) else "–"
                for lo, hi in zip(ahead["lo"], ahead["hi"], strict=True)
            ],
            "model": ahead["cams"].map(pm_fmt),
        }
    )
    rows = [pts[["at", "said", "now", "kind", "model"]].assign(range="–")]
    rows = pd.concat([*rows, coming] if len(coming) else rows, ignore_index=True)
    near = alt.selection_point(fields=["at"], nearest=True, on="pointerover", empty=False)
    tips = [("said", "day"), ("now", "pm25"), ("kind", "data_col"), ("model", "cams_model")]
    if (rows["range"] != "–").any():
        tips.append(("range", "td_fc_range"))
    return (
        alt.Chart(rows)
        .mark_rule(color=DARK["ink-3"])
        .encode(
            x=x,
            y=alt.value(0),
            y2=alt.value("height"),
            opacity=alt.condition(near, alt.value(0.8), alt.value(0)),
            tooltip=[alt.Tooltip(f"{name}:N", title=t(word)) for name, word in tips],
        )
        .add_params(near)
    )


def _days_ahead(ahead: pd.DataFrame, x: alt.X, phone: bool) -> list[alt.Chart]:
    if ahead.empty:
        return []
    a = ahead.copy()
    # the raw computer estimate is grey: it is not corrected, so it gets no level colour here
    a["c"] = [colour(v) if own else DARK["ink-2"] for v, own in zip(a["pm"], a["own"], strict=True)]
    a["txt"] = a["pm"].map(pm_fmt)
    a["end"] = a["hi"].fillna(a["pm"])
    base = alt.Chart(a).encode(x=x, y="pm:Q")
    stroke = alt.Stroke("c:N", scale=None)
    empty = dict(opacity=1, strokeWidth=2.6, fill=DARK["ground"])
    return [
        base.transform_filter("isValid(datum.lo)")
        .mark_bar(width=12 if phone else 14, color=DARK["teal"], opacity=0.45)
        .encode(y=alt.Y("lo:Q"), y2="hi:Q"),
        base.transform_filter("datum.own")
        .mark_point(shape="diamond", size=130 if phone else 190, **empty)
        .encode(stroke=stroke),
        base.transform_filter("!datum.own").mark_circle(size=120, **empty).encode(stroke=stroke),
        base.mark_text(dy=-15, fontSize=TEXT, fontWeight=600, color=DARK["ink"]).encode(
            y="end:Q", text="txt:N"
        ),
    ]


def label_spots(values: list[float], top: float) -> list[float]:
    """Heights for the names at the line ends: apart from each other and inside the chart."""
    gap, spots = top * 0.065, list(values)
    order = sorted(range(len(values)), key=lambda i: values[i])
    floor = -gap
    for i in order:
        floor = spots[i] = max(values[i], floor + gap)
    roof = top + gap
    for i in reversed(order):  # too high: push down again
        roof = spots[i] = min(spots[i], roof - gap)
    return spots


def compare_lines(pts: pd.DataFrame, cities: list[dict], phone: bool) -> alt.LayerChart:
    """Up to four cities, one line each. `pts`: one row per city and calendar day (code,
    local_date, pm; an empty pm is a day without data and stays a gap). `cities`: code, name
    (with its data sign), short (the name alone), colour and kind over the period; estimates get
    broken lines."""
    days = sorted(pts["local_date"].unique())
    n = len(days)
    pts = pts.assign(at=pts["local_date"].map({day: i for i, day in enumerate(days)}))
    pts = pts.sort_values(["code", "at"]).reset_index(drop=True)
    pts["c"] = pts["code"].map({c["code"]: c["colour"] for c in cities})
    pts["kind"] = pts["code"].map({c["code"]: c["kind"] for c in cities})
    empty = pts["pm"].isna()
    by_city = empty.groupby(pts["code"])
    # a day between two gaps has no neighbour to draw a line to: it gets a dot
    pts["lone"] = (
        ~empty & by_city.shift(1, fill_value=True) & by_city.shift(-1, fill_value=True)
    )  # fmt: skip

    high = pts["pm"].max()
    high = 60.0 if pd.isna(high) else max(60.0, float(high))
    step = next(s for over, s in ((400, 200), (200, 100), (100, 50), (0, 25)) if high > over)
    top = float(-(-high // step) * step)
    # beside the chart, room for the longest name; `px` is about one pixel in days
    longest = max(len(c["short"]) for c in cities)
    room = 0.01 if phone else (36 + 8.4 * longest) / 780
    span = max(n - 1, 1)
    px = span / (1 - room) / 780
    left, right = -span * (0.045 if phone else 0.016), span / (1 - room)
    ticks = _day_ticks(pd.Series(days), phone)
    x = alt.X(
        "at:Q",
        scale=alt.Scale(domain=[left, right], nice=False, zero=False),
        axis=named_axis(ticks, grid=False, ticks=False, labelOverlap=False, domain=False),
    )
    marks = [step * i for i in range(int(top // step) + 1)]
    y = alt.Y(
        "pm:Q",
        title=None,
        scale=alt.Scale(domain=[0, top], nice=False),
        axis=alt.Axis(values=marks, domain=False, ticks=False, grid=False),
    )
    grid = pd.DataFrame({"pm": marks, "at": left, "end": n - 1})
    levels = pd.DataFrame(
        [{"lo": c[2], "hi": min(up, top), "c": DARK_COLORS[i], "a": left}
         for i, (c, up) in enumerate(zip(CATEGORIES, [*[c[2] for c in CATEGORIES[1:]], top],
                                         strict=True)) if c[2] < top]
    )  # fmt: skip
    hue = alt.Color("c:N", scale=None)
    base = alt.Chart(pts).encode(x=x, y=y, color=hue)
    layers = [
        alt.Chart(grid).mark_rule(color=DARK["line"]).encode(x=x, x2="end:Q", y=y),
        alt.Chart(levels)
        .mark_rect(xOffset=0, x2Offset=5)
        .encode(x="a:Q", x2="a", y="lo:Q", y2="hi:Q", color=hue),
        # invalid=None: an empty day breaks the line instead of being bridged
        base.mark_line(invalid=None, strokeWidth=1.5 if n > 180 else 2.2).encode(
            detail="code:N",
            strokeDash=alt.StrokeDash(
                "kind:N",
                scale=alt.Scale(
                    domain=["sensor", "mixed", "estimated", "unavailable"],
                    range=[[1, 0], [2, 4], [9, 5], [1, 4]],
                ),
                legend=None,
            ),
        ),
        base.transform_filter("datum.lone").mark_circle(size=22, opacity=1),
    ]
    ends = pts[~empty].groupby("code").tail(1).copy()
    if len(ends):
        dot = dict(size=80, opacity=1, stroke=DARK["ground"], strokeWidth=2)
        layers.append(alt.Chart(ends).mark_circle(**dot).encode(x=x, y=y, color=hue))
    if len(ends) and not phone:  # on phones the list of cities above is the key
        ends["name"] = ends["code"].map({c["code"]: c["short"] for c in cities})
        ends["spot"] = label_spots(list(ends["pm"]), top)
        ends["from"], ends["to"] = ends["at"] + 8 * px, n - 1 + 24 * px
        ends["say"] = n - 1 + 30 * px
        layers += [
            alt.Chart(ends).mark_rule(strokeWidth=1.4).encode(
                x=alt.X("from:Q"), x2="to:Q", y="pm:Q", y2="spot:Q", color=hue
            ),
            alt.Chart(ends)
            .mark_text(align="left", baseline="middle", fontSize=TEXT, fontWeight=600,
                       color=DARK["ink"])
            .encode(x="say:Q", y="spot:Q", text="name:N"),
        ]  # fmt: skip
    # pointing anywhere names the nearest day and gives every city's value ("–" = no data)
    wide = pd.DataFrame({"at": range(n), "said": [day_label(pd.Timestamp(d)) for d in days]})
    for i, c in enumerate(cities):
        mine = pts[pts["code"] == c["code"]].set_index("at")["pm"]
        wide[f"v{i}"] = wide["at"].map(mine).map(pm_fmt)
    near = alt.selection_point(fields=["at"], nearest=True, on="pointerover", empty=False)
    layers += [
        base.mark_circle(size=70, stroke=DARK["ground"], strokeWidth=1.5).encode(
            opacity=alt.condition(near, alt.value(1), alt.value(0))
        ),
        alt.Chart(wide)
        .mark_rule(color=DARK["ink-3"])
        .encode(
            x=x,
            y=alt.value(0),
            y2=alt.value("height"),
            opacity=alt.condition(near, alt.value(0.8), alt.value(0)),
            tooltip=[alt.Tooltip("said:N", title=t("day"))]
            + [alt.Tooltip(f"v{i}:N", title=c["name"]) for i, c in enumerate(cities)],
        )
        .add_params(near),
    ]
    return alt.layer(*layers).properties(height=280 if phone else 400)


def hour_bars(h: pd.DataFrame, phone: bool) -> alt.LayerChart:
    """One city's newest hours (loader.recent_hours): a filled bar is a sensor hour, an outlined
    one the computer estimate; an hour without a value has no bar."""
    at = pd.to_datetime(h["local_date"]) + pd.to_timedelta(h["local_hour"], unit="h")
    h = h.assign(at=at).set_index("at").sort_index()
    h = h.reindex(pd.date_range(h.index.min(), h.index.max(), freq="h"))
    sensor = h["pm25_provenance"].isin(pv.SENSOR_KINDS)
    bars = pd.DataFrame(
        {
            "i": range(len(h)),
            "pm": h["pm25"].to_numpy(),
            "c": h["pm25"].map(colour).to_numpy(),
            "f": [colour(v) if s else DARK["ground"] for v, s in zip(h["pm25"], sensor,
                                                                    strict=True)],
            "when": [f"{short_day(x)}، {ltr(f'{x:%H:%M}')}" if ur() else f"{x:%d %b, %H:%M}"
                     for x in h.index],
            "txt": h["pm25"].map(pm_fmt).to_numpy(),
            "level": h["pm25"].map(cat_name).to_numpy(),
            "kind": h["pm25_provenance"].map(prov_label).to_numpy(),
        }
    )  # fmt: skip
    every = 12 if phone else 6
    ticks = {i: f"{x:%H:%M}" for i, x in enumerate(h.index) if x.hour % every == 0}
    new_days = pd.DataFrame(
        [{"i": i, "day": short_day(x)} for i, x in enumerate(h.index) if x.hour == 0],
        columns=["i", "day"],
    )
    top = max(60.0, float(bars["pm"].max()) * 1.16) if bars["pm"].notna().any() else 60.0
    x = alt.X(
        "i:O",
        scale=alt.Scale(domain=list(range(len(h))), paddingInner=0.3, paddingOuter=0.05),
        axis=named_axis(ticks, ticks=False, labelOverlap=True),
    )
    y = alt.Y("pm:Q", title="PM2.5, µg/m³", scale=alt.Scale(domain=[0, top], nice=False),
              axis=alt.Axis(tickCount=4, domain=False, ticks=False))  # fmt: skip
    day = alt.Chart(new_days).encode(x=alt.X("i:O", bandPosition=0))
    return alt.layer(
        alt.Chart(bars)
        .transform_filter("isValid(datum.pm)")
        .mark_bar(strokeWidth=1.5)
        .encode(
            x=x,
            y=y,
            fill=alt.Fill("f:N", scale=None),
            stroke=alt.Stroke("c:N", scale=None),
            tooltip=[
                alt.Tooltip("when:N", title=t("hour")),
                alt.Tooltip("txt:N", title=t("pm25")),
                alt.Tooltip("level:N", title=t("category")),
                alt.Tooltip("kind:N", title=t("data_col")),
            ],
        ),
        day.mark_rule(color=DARK["edge"], strokeDash=[3, 3]),
        day.mark_text(align="left", dx=6, fontSize=TEXT, color=DARK["ink-2"]).encode(
            y=alt.value(10), text="day:N"
        ),
    ).properties(height=290)


def smoke_bars(h: pd.DataFrame, start, end, phone: bool) -> alt.LayerChart:
    """One city's smoke risk (0 to 100), one bar per calendar day from start to end. A day without
    a score has no bar; pointing at it says so."""
    days = pd.DataFrame({"local_date": pd.date_range(pd.Timestamp(start), pd.Timestamp(end))})
    h = h.assign(local_date=pd.to_datetime(h["local_date"]))
    d = days.merge(h, on="local_date", how="left")

    def words(col: str) -> list[str]:
        return ["–" if pd.isna(v) else f"{v:.0f}" for v in d[col]]

    bars = pd.DataFrame(
        {
            "i": range(len(d)),
            "score": d["smoke_risk_score"],
            "said": d["local_date"].map(day_label),
            "risk": words("smoke_risk_score"),
            "fires": words("upwind_fires_48h"),
            "pm": d["pm25_best_mean"].map(pm_fmt),
        }
    )
    ticks = _day_ticks(d["local_date"], phone)
    x = alt.X(
        "i:O",
        scale=alt.Scale(domain=list(range(len(d))), paddingInner=0.18, paddingOuter=0.05),
        axis=named_axis(ticks, ticks=False, labelOverlap=False),
    )
    y = alt.Y("score:Q", title=None, scale=alt.Scale(domain=[0, 100], nice=False),
              axis=alt.Axis(values=[0, 50, 100] if phone else [0, 25, 50, 75, 100],
                            domain=False, ticks=False))  # fmt: skip
    near = alt.selection_point(fields=["i"], on="pointerover", empty=False)
    base = alt.Chart(bars).encode(x=x)
    return alt.layer(
        base.transform_filter("isValid(datum.score)")
        .mark_bar()
        .encode(y=y, color=alt.condition(near, alt.value(DARK["ink"]), alt.value(FIRE))),
        # the whole height of a day answers to the pointer, also where there is no bar
        base.mark_bar(opacity=0.001, color=DARK["ink"])
        .encode(
            y=alt.value(0),
            y2=alt.value("height"),
            tooltip=[
                alt.Tooltip("said:N", title=t("day")),
                alt.Tooltip("risk:N", title=t("attr_score")),
                alt.Tooltip("fires:N", title=t("upwind_fires")),
                alt.Tooltip("pm:N", title=t("pm25")),
            ],
        )
        .add_params(near),
    ).properties(height=210 if phone else 270)


def month_hours(hm: pd.DataFrame, phone: bool) -> alt.Chart:
    """Average PM2.5 by hour of the day (across) and month (down); brighter = dirtier."""
    hm = hm.copy()
    months = sorted(map(pd.Timestamp, hm["month"].unique()))
    label = {m: short_day(m, year=True) for m in months}
    hm["label"] = hm["month"].map(lambda m: label[pd.Timestamp(m)])
    hours = list(range(0, 24, 6 if phone else 3))
    return (
        alt.Chart(hm)
        .mark_rect(stroke=DARK["ground"], strokeWidth=1.5)
        .encode(
            x=alt.X("local_hour:O", scale=alt.Scale(domain=list(range(24))),
                    axis=named_axis({h: f"{h:02d}:00" for h in hours}, ticks=False,
                                    labelOverlap=True)),
            y=alt.Y("label:O", title=None, sort=[label[m] for m in months],
                    axis=alt.Axis(labelOverlap=False, ticks=False, domain=False)),
            color=alt.Color(
                "pm25:Q",
                title=t("pm25_axis"),
                scale=alt.Scale(range=HEAT),  # sequential: one hue, dark to bright
                legend=alt.Legend(orient="top", gradientLength=180, gradientThickness=10),
            ),
            tooltip=[
                alt.Tooltip("label:O", title=t("month")),
                alt.Tooltip("local_hour:O", title=t("hour")),
                alt.Tooltip("pm25:Q", format=".0f", title=t("pm25")),
            ],
        )
        .properties(height=90 + 21 * len(months))
    )  # fmt: skip
