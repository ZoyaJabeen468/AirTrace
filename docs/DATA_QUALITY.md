# Data quality: what each number is, and how fresh (P0-2)

Every PM2.5 value AirTrace shows now says **what kind of number it is** and **how fresh** the
underlying observation is. This page defines the labels, the rules behind them, the tests, and
what is still not known.

## 1. The labels

| Label (site) | `pm25_provenance` | Meaning |
|---|---|---|
| ● Sensor measured | `measured` | Readings from an official monitor, or from low-cost sensors whose brand has no tested correction (used as reported) |
| ● Sensor measured, calibrated | `calibrated` | Low-cost sensor readings corrected for their brand's known error ([CALIBRATION.md](CALIBRATION.md)). **Still low-cost sensors, not official monitors.** No AirTrace sensor is claimed to be reference-grade |
| ◐ Partly estimated | `mixed` (daily only) | Sensors covered some hours of the day but fewer than 75 %; the rest is the computer estimate |
| ○ Computer estimate | `estimated` | No sensor reported, so the value is the CAMS model × a ratio learned from sensor cities. **Not a measurement** |
| – No data | `unavailable` | No value at all. Nothing is filled in |

Where it appears: the overview's coverage line, ranking (column "Data" on every screen size, and
a "Sensor-measured only" filter), the map (filled dot = sensors, faded = partly estimated, empty
ring = computer estimate), each city page (badge, hours from sensors, sensors reporting, newest
reading and its freshness, a warning box for estimates), the history chart (one dot per day
showing its kind; missing days are gaps), the compare page (● ◐ ○ after each city's name,
dashed/dotted lines for estimated/mixed cities, "Days from sensors" in the table) and the
"Data trust" page (a per-city coverage table).

## 2. How a value gets its label

**Hourly (`fct_city_hourly`).** For each city and hour the displayed value is the first that
exists:

1. official monitor (`reference`) → `measured`
2. 3+ unflagged low-cost sensors, median (`sensors`) → `calibrated` if any of them has a brand
   correction, else `measured`
3. **new:** 1–2 unflagged low-cost sensors, median (`sensors_limited`) → same rule
4. CAMS × this city's own recent ratio (`cams_city`) → `estimated`
5. CAMS × the other cities' ratio (`cams_national`) → `estimated`
6. nothing → `unavailable`

`sensors_used` and `sensors_calibrated` record how many sensors were behind each value, so "1
sensor" is never hidden behind the same word as "31 sensors".

**Daily (`fct_city_daily`).** A day is `measured` or `calibrated` if sensors gave **at least 75 %
of its hours with a value** (`calibrated` when at least half of those sensor hours are
calibrated), `estimated` if no hour came from sensors, `mixed` otherwise, `unavailable` with no
value. New columns: `sensor_share`, `completeness` (hours with a value ÷ 24),
`hours_sensors_limited`, `hours_calibrated`, `hours_estimated`.

**City status (`fct_city_status`, published as `city_status`).** One row per city over the 7 days
before the data's own end (not the clock, so the table stays true when read later): sensors
linked / active / reporting in the last 24 h (unflagged), calibrated sensors, readings and valid
readings in 24 h, newest sensor reading (`last_sensor_reading_utc`), measured / calibrated /
estimated share and completeness, and `coverage_7d` (`sensor` ≥ 75 % of hours, `mixed`,
`estimated`, `unavailable`).

Caution: `latest_provenance` describes the newest hour of the whole table. CAMS runs a few hours
ahead of sensor data, so that hour is usually an estimate even in well-covered cities. Use the
daily label or `coverage_7d` instead; the dashboard does.

## 3. Why 1–2 sensors are now used (the Abbottabad regression)

Before P0-2 a city needed 3+ sensors in an hour, otherwise the site showed the CAMS estimate.
Abbottabad, over 60 days: 911 hours with 1 sensor, 518 with 2, only 5 with 3+. So the site showed
the model almost all the time, while real sensors were reporting.

The rule's purpose was robustness: with 3+ sensors the median ignores one faulty device. Rather
than lower it blindly, it was tested. **Leave-one-out test** (local warehouse, 2025 onward, every
city-hour with 5+ sensors, 133,462 hours in 12 cities): hide the sensors, use 1 or 2 of them (or
the estimate), and compare with the median of the *other* sensors.

| Value used | Mean error vs the other sensors (µg/m³) |
|---|---|
| 1 sensor | 14.4 |
| 2 sensors (mean) | 11.2 |
| CAMS × city ratio | 23.7 |
| CAMS × national ratio | 27.2 |

A single sensor was closer than the estimate **in every city**. Even when the 2 sensors disagree
(6 % of pairs), their mean (error 33.9) beats the estimate (58.5). A "plausibility gate" that
drops readings far from the estimate would have dropped readings that were still better than the
estimate, so none was added. The existing flags (stuck for 6 h, above 1000, far from peers) still
apply.

**What did not change.** The **3-sensor consensus stays the truth** used to judge forecasts,
learn CAMS ratios and score reliability (`fct_source_comparison_hourly.best_truth_pm25`,
`min_lowcost_sensors: 3`). The forecast models, their scores and the reliability scores are
untouched. Only the displayed value and the labels changed.

**Correction (P0-2b): the knock-on effect on the smog alerts was large, not small.** An earlier
version of this page said the alert correction would "move a little towards the sensors". The
deployment check showed otherwise. For a city with no forecast of its own, the smog alert is raw
CAMS × a multiplier, "our number ÷ raw CAMS" over the last 7 days (`daily_alerts.cams_ratio`,
clamped to 0.5–3). Once "our number" followed 1–2 sensors, the multiplier for the 14–20 Dec 2026
window rose from 1.39 to 3.00 in Sukkur, 1.39 → 2.73 Hyderabad, 1.39 → 2.43 Larkana and
1.42 → 1.74 Abbottabad, and the 20 Dec run sent alerts for Abbottabad, Hyderabad and Sukkur.
Hyderabad and Larkana rested on a single sensor; Abbottabad on two that disagree (section 4).
Section 4 describes the safeguard that now applies.

## 4. When 2 sensors disagree, and what the smog alerts use (P0-2b)

**Detecting a disagreeing pair.** The peer check (`int_sensor_hourly_flags`) needs 3 sensors, so it
can never catch two sensors that disagree. Abbottabad shows why this matters: sensor 14671500
read about 199–214 µg/m³ while 14671546 read 30–61, and the page showed their mean (131) against
a CAMS value of 45. We cannot tell which one is right: there is no official monitor there.

The rule was set from data, not picked: in city-hours with 5+ sensors (2025 onwards, 133,462
pairs, 12 cities), every pair of sensors was compared with the median of the *other* sensors.

| high ÷ low reading | share of pairs | pair mean off by | model estimate off by |
|---|---|---|---|
| under 1.5× | 75 % | 9.2 | 26.3 |
| 1.5–2× | 14 % | 14.8 | 28.4 |
| 2–3× | 7 % | 17.0 | 29.3 |
| 3–4× | 1.6 % | 19.2 | 33.1 |
| 4× and over | 1.7 % | 29.2 | 40.1 |

(µg/m³, mean absolute error.) A pair is **"disagree"** when the higher reading is more than
**2×** the lower one *and* more than **30 µg/m³** above it (`pair_disagree_ratio`,
`pair_disagree_gap` in `dbt_project.yml`). That marks 6 % of pair-hours, where the pair mean is
off by 27 µg/m³ on average against 10 for the rest. The pair mean is still better than the model
(43.5) even then, so **the displayed value is not changed**: it is labelled instead.

* `fct_city_hourly.sensor_agreement`: `reference`, `consensus` (3+), `agree` (2 within the rule),
  `disagree`, `single` (1 sensor), `none`.
* `fct_city_daily`: `hours_corroborated` (reference, 3+ or an agreeing pair),
  `hours_single_sensor`, `hours_sensors_disagree`, and `sensor_check`:
  `sensors_disagree` (a quarter or more of the sensor hours disagree), `corroborated` (75 %+ of
  the day's hours cross-checked), `uncorroborated`, `no_sensor`. Also the day's CAMS ratios
  (`cams_city_ratio`, `cams_national_ratio`).
* Dashboard: "⚠ Sensors disagree" next to the label on the city page, in the ranking and on the
  map, and a warning saying the value is the average of the two and which one is right is unknown.
  The headline "worst air (sensor-measured)" tile skips such cities.

**The alert safeguard.** In the 7-day multiplier a day keeps its own value only when it can be
trusted: `sensor_check` = `corroborated` (sensor-checked) or `no_sensor` (already the model
estimate). A day resting on one sensor, on a disagreeing pair, or on too few cross-checked hours
counts as **CAMS × the city's 3+-sensor ratio** for that day, else the national ratio, which is
what those days showed before P0-2. The other rules are unchanged: complete days only (20+ hours),
the last 7, ratio of sums, clamp 0.5–3, Unhealthy from 55.5. New: a city with **fewer than 3**
usable days gets the latest national ratio (it used to get 1.0, raw CAMS). The alert feed shows
`multiplier`, `multiplier_basis` (`recent_days` or `national`) and `multiplier_sensor_days` for
every corrected-CAMS row. **One unverified sensor can no longer set a city's alerts**, and two
sensors that agree for most of the day still count. Thresholds were not changed.

Replay over the 90 days to 15 Dec 2026 (local warehouse; the multiplier for each day applied to
the next day's CAMS mean):

| city | median multiplier: before P0-2 / P0-2 / now | alert-level days: before / P0-2 / now |
|---|---|---|
| Sukkur | 1.36 / 2.41 / 1.36 | 40 / 70 / 42 |
| Hyderabad | 1.65 / 2.83 / 2.39 | 35 / 47 / 43 |
| Abbottabad | 1.36 / 1.20 / 1.24 | 25 / 16 / 22 |
| Larkana, Lahore, Kasur, Turbat | unchanged | unchanged |

Hyderabad stays higher than before P0-2 because, until early December, its own 3+-sensor
cross-check put the ground level at about 3× CAMS (`cams_city_ratio` 2.9–3.0): that is a
checked ratio, not one sensor. ("Before P0-2" in this table is approximated per day.)

**City page vs alert.** The city page used to show only raw CAMS for cities without a forecast
(e.g. Abbottabad 34, "Moderate") while the alert used the corrected value (61, "Unhealthy"). Now
the forecast card names raw CAMS "uncorrected" and adds a "Smog-alert estimate: CAMS × 1.41"
line with the value the alerts use, explaining where the multiplier comes from. The smog banner
says when the worst city is a computer estimate ("Turbat (345, computer estimate, no sensor
check)").

## 5. Freshness

Measured from the **observation's own timestamp** (`last_sensor_reading_utc`), not from when the
page is opened or when the pipeline ran.

| Level | Age of the newest sensor reading | Why |
|---|---|---|
| Fresh | ≤ 16 h | The pipeline runs every 12 h and sensor data lags about 3 h |
| Delayed | ≤ 28 h | One run was missed |
| Old (stale) | ≤ 7 days | |
| No recent reading | > 7 days, missing, or more than 1 h in the future (invalid) | |

The site-wide "data is X hours old" warning (Fix 5) is unchanged.

### Forecasts (P0.3 step 2)

Each forecast records its inputs (P0.3 step 1). The public city page uses them
(`dashboard/forecast_rules.py`):

| Input state | Rule | Public city page | Experts' page |
|---|---|---|---|
| complete | truth from the issue day, day over, 24 CAMS hours | shown, with when and from what it was made | value, "Shown" |
| partial | day not over, truth from the day before, or CAMS hours missing | shown with a warning | value, "Shown with a warning" |
| dated | newest truth exactly 2 days old | shown with a warning | value, "Shown with a warning" |
| stale | newest truth **more than 2 days** old | **withheld**, reason shown, raw CAMS kept | value, "Withheld" |
| unavailable | no truth or no CAMS on the issue day | **withheld**, reason shown, raw CAMS kept | value, "Withheld" |
| not_recorded | issued before P0.3 (inputs never written down) | shown, "freshness was not recorded" | value, "Shown, input freshness not recorded" |

The smog alerts keep using our forecast (values unchanged) but carry the same states: each
alert day and outlook row has the input provenance of the forecast it used, and the banner,
"Get alerts" page and city page show a note for stale, unavailable, partial, 2-day-old and
not-recorded inputs (none for complete ones).

Why 2 days: in the P0.3 investigation, forecasts issued without the issue day's own truth
missed by 21.3 µg/m³ on average against 12.9 for the rest. That supports "missing recent truth
makes forecasts worse", not the exact 2-day line: step 3 below found the loss already at 1 day
old, and too few cases at 2 or more days to place a boundary. The rule is a display policy and
was not tuned on these results. The smog alerts are not affected by this rule (see §7).

### Forecast accuracy by input quality (P0.3 step 3)

`src/airtrace/forecast/quality.py` scores the forecasts we already have by the state of their
inputs and publishes the open table `forecast_quality` (shown on the experts' Forecasts page).
Evaluation only: no model, forecast, rule or alert changes.

* **Two sets, never mixed.** *backtest*: the walk-forward test; its input state is
  *reconstructed* with the same rule the live forecasts use (`forecast/predict.provenance`) on
  today's rebuilt data, as if the forecast were made at 08:15 PKT the next morning. *live*:
  issued forecasts with the state *recorded* when they were made; versions issued before
  recording began (22 Dec 2026 PKT) are `not_recorded` (never reclassified from today's data, never "stale").
* **Groups:** the pipeline's `input_day_status`, the website's rule (complete / partial /
  dated / stale / unavailable), whether the issue day had its own qualifying truth, truth age
  (0, 1, 2, 3–7, 8+ days), sensor hours on the issue day, and weather source.
* **First and latest versions.** Live forecasts are reissued (two runs a day, re-runs). *first*
  is the first version issued, *latest* the last one issued before the target day ended; each
  keeps its own issue time and inputs; each is counted once per model, city, issue day and lead
  day. Lead day 1 is usually issued during its own target day (the issue day is the last
  complete day), which `hours_into_target_day` records.
* **Persistence** is the last qualifying truth known when the forecast was made: the
  forecast's own `truth_latest_date`, or, for versions without a record, the newest truth day
  that had ended at `issued_at_utc`. Every model, raw CAMS (live only) and persistence are
  scored on exactly the same rows.
* **Uncertainty:** 95 % ranges of skill and bias from a week-block bootstrap (2,000 draws,
  whole issue weeks resampled). Fixed in advance: fewer than 50 forecasts or 4 weeks =
  "insufficient" (no range); a range above 0 = better than persistence, below 0 = worse,
  including 0 = no clear difference.

Results (published data of 22 Dec 2026, combined model, both lead days together):

| Backtest group (reconstructed) | Forecasts | Weeks | MAE | Persistence MAE | Bias (95 % range) | Skill vs persistence (95 % range) |
|---|---|---|---|---|---|---|
| Issue day had its own truth | 9,299 | 61 | 12.9 | 14.8 | +0.1 (−1.3 to +1.4) | +12.3 % (+9.4 to +14.6): better |
| No qualifying truth on the issue day | 215 | 50 | 21.3 | 17.1 | −11.4 (−18.6 to −5.1) | −24.3 % (−64 to +1): no clear difference |
| … truth 1 day old | 102 | 36 | 18.5 | 18.4 | −10.2 (−17.0 to −5.0) | −0.1 % (−47 to +24): no clear difference |
| … 2 days old | 37 | 22 | 23.1 | 13.8 | −13.5 | insufficient |
| … 3–7 days old | 59 | 29 | 18.7 | 14.3 | −4.6 (−12.8 to +4.3) | −30.5 % (−127 to +16): no clear difference |
| … 8+ days old | 17 | 9 | 42.9 | 25.8 | −37.2 | insufficient |

What this supports:

* **Supported:** with the issue day's own truth, forecasts beat persistence.
* **Supported, but smaller than the table suggests:** without it they are less accurate. The
  table's gap (21.3 against 12.9, 65 %) partly compares harder cities and seasons with easier
  ones: Sukkur alone is 58 of the 215 forecasts, mostly in winter smog, where the model reads
  too low even with fresh data. Against the same city, month and lead day the misses are 24 %
  larger (range +7 % to +46 %; without Sukkur +30 %, +8 % to +58 %;
  `quality.matched_comparison`).
* **Not established:** that these forecasts generally read too low (without Sukkur the bias is
  -3.2, range -7.5 to +2.0), or that they are worse than persistence (only the two-days-ahead
  forecasts are: -41 %, -87 to -7; next-day ones show no clear difference).
* **No threshold:** the loss shows at 1 day old; 2 days and older are too few to rank, so the
  2-day line is neither confirmed nor refuted.
* **Partial days** made before the day is over (evening runs) cannot be tested by the backtest:
  its days are always over, so its "partial" means truth 1 day old.
* **Live:** 11 issue days in 3 weeks, 6 forecasts per model with recorded inputs: all
  "insufficient". Reissued versions moved by a median 4 µg/m³ (29 of 259 changed health level).

The 50-forecast and 4-week limits were set before the results. Pooling both lead days, and the
matched comparison, were added after seeing how small the groups were; read them as exploratory.
Per-lead results are in the table with `lead_day` 1 and 2.

### Forecast skill city by city (P0.3 step 4)

An average can hide a weak city. `quality.city_skill` scores each city, model and lead day
against persistence on the same rows, with step 3's metrics, week-block range and evidence rule
(under 50 forecasts or 4 weeks = "insufficient"). The limits, and not pooling lead days, were
fixed before any city's result was seen. Open table: `forecast_city_skill`; shown on the experts'
Forecasts page, weakest city first. Evaluation only.

Backtest, combined model, data of 22 Dec 2026 (skill vs persistence, 95 % range):

| City | Next day | Day after | Months |
|---|---|---|---|
| Abbottabad | insufficient (29 forecasts) | insufficient (29) | 3 |
| Sukkur | -1.0 % (-39 to +23): unclear | -16.8 % (-61 to +17): unclear | 6 |
| Quetta | -0.2 % (-8 to +7): unclear | -0.2 % (-11 to +8): unclear | 12 |
| Hyderabad | +8.2 % (-16 to +24): unclear | +9.4 % (-15 to +24): unclear | 12 |
| Multan | +10.7 % (+7 to +15): better | +9.2 % (-0.4 to +17): unclear | 12 |
| Bahawalpur, Faisalabad, Gujranwala, Islamabad, Karachi, Lahore, Peshawar, Rawalpindi, Sialkot | +6.9 to +13.7 %: better | +10.4 to +17.4 %: better | 12 |

* Better in 10 of 14 cities for the next day and 9 of 14 for the day after; worse in none.
  Six cities have no sensor truth and cannot be scored.
* **Checks.** The labels are the same with 2- and 4-week blocks, and without the forecasts that
  lacked the issue day's truth, except for the day-after forecasts of Multan (borderline) and
  Sukkur. Leaving out one calendar month changes three: Multan and Faisalabad (day after) and
  Rawalpindi (next day). With a range strict enough for all 26 comparisons at once, 6 of the 10
  next-day and 7 of the 9 day-after "better" labels remain.
* **It describes days with fresh sensor data.** Bahawalpur, Faisalabad, Gujranwala and Multan
  score "better" on 1 to 2 forecasts made without it, and have had none since 5 Dec 2026: their
  result does not cover their present forecasts, which the city page withholds. The page shows each city's current
  input state beside its past result and names these cities in a warning.
* **Live:** every city is "insufficient" (at most 11 forecasts per city and lead day).

### A range from past errors on the city page (P0.3 step 5)

One number looks more certain than it is. Under our forecast, the city page now gives a range
from past tests and the average past miss next to that of repeating the last sensor day.
`forecast/ranges.py` builds the open table `forecast_ranges`. No forecast value is changed.

* **Range:** the forecast x the 10th and 90th percentile of observed / forecast, per city and
  lead day, from backtest forecasts made on a complete day of data. It describes past errors; it
  is not a probability, and the page gives no confidence figure.
* **Shown only where it passed a check, fixed before any result was seen:** July to 20 Dec 2026,
  each month judged by a range learned from earlier target days only; 75-90 % of values inside,
  and at least 70 % in October to December; at least 50 forecasts in 4 weeks for both.
* **Why a ratio.** Three methods were compared on those months. A fixed +/- range held 82 % on
  average but only 63 % in October to December, when it matters most. The ratio held 81 % and
  76 %, with the best interval score. (Nearest 100 similar forecasts: 78 % and 71 %.)

| Result (data of 22 Dec 2026) | Next day | Day after |
|---|---|---|
| Shown | Bahawalpur, Faisalabad, Islamabad, Karachi, Lahore, Multan, Rawalpindi, Sialkot, Quetta | Faisalabad, Gujranwala, Islamabad, Lahore, Peshawar, Rawalpindi, Sialkot |
| Failed the check | Gujranwala (74.8 %), Peshawar (74.7 %; Oct-Dec 69.2 %) | Bahawalpur, Karachi, Quetta (Oct-Dec 67.2, 59.5, 69.6 %), Multan (91.7 %, too wide) |
| Too few forecasts | Abbottabad, Hyderabad, Sukkur | Abbottabad, Hyderabad, Sukkur |

* Range and track record appear only under a forecast made from a complete day of data. Withheld
  forecasts and those shown with a warning get neither: the tests do not describe them.
* **Limits.** The method was chosen on the same months as the check, so real coverage may be a
  little lower. Backtest weather is the ERA5 record while live forecasts use forecast weather; an
  earlier count of live forecasts held only 68.5 %. The page says real forecasts may miss more often.
* **Live test.** Learning stops before 21 Dec 2026, so real forecasts from then on are untouched
  (`live_*`). After 50 of them in 4 weeks, a range that held under 70 % is no longer shown.

### The test period from 21 December 2026 (P0.3 step 7)

A test is only fair on days that played no part in building what is tested. The past-year test
(backtest) helped choose our models, so it cannot also be the final judge. Forecasts issued from
**21 December 2026** on are kept for that.

**Rules while it runs**

* Nothing is chosen or adjusted because of these days: no model, setting, feature, limit or
  display rule. They only judge.
* The past-year test stops before them (`TEST_PERIOD_FROM` in `forecast/backtest.py`): it has no
  issue or target day from 21 December on. Until this step it had no end date, and its weekly run
  had begun to take in the new days: 31 forecasts per model by 26 December. Without them its
  results hardly change (next day 10.59 % to 10.62 % better than repeating, day after 13.62 % to
  13.66 %).
* The models still learn from each new day of data before they forecast, as in real use. What
  stays fixed is the method.
* A result counts from 50 forecasts over at least 4 weeks, for each forecast day on its own.
  Until then the experts' page says "too few", with the count.
* `tests/test_test_period.py` fails if the method (models, features, the issuing step and the two
  dbt tables behind them) or a limit changes. A wanted change is first written in the table below;
  results before and after it are then judged apart.

**What was fixed when.** The models and features have not changed since before 21 December. The
50-forecast and 4-week limits were written on 22 December, one day into the test period; some
earlier real forecasts had already been scored by then. The rules for ranges were written on
24 December; they learn only from days before the period.

| Date | Change since 21 December | Forecast values |
|---|---|---|
| 22 Dec 2026 | Each forecast records its inputs (step 1) | Identical, 66 of 66 compared |
| 22 Dec 2026 | Stale forecasts withheld on public pages (step 2) | Unchanged, display only |
| 24 Dec 2026 | Range from past errors on the city page (step 5) | Unchanged, display only |

State on 26 December: 47 forecasts from one week. The average miss is 20.5, against 23.7 for
repeating the last sensor day. The next day is 26.8 % better and the day after 3.4 % worse. All of
this is too few to judge.

## 6. Tests

* dbt unit tests (`dbt/models/gold/_unit_tests.yml`, run on every `dbt build` on DuckDB and
  BigQuery): the hourly tiers (Abbottabad with 1 sensor → `sensors_limited`, `measured`, 40; with
  1 of 2 sensors calibrated → `calibrated`; 3+ consensus; city ratio; national ratio; no value →
  `unavailable`), the daily 75 % rule (exactly 75 % → measured, below → mixed, calibrated
  majority, all-estimate, no value), and the city status counts and coverage.
* dbt data tests: accepted values for every provenance column, `sensor_share` and shares between
  0 and 1, one status row per city.
* `tests/test_provenance.py`: labels for older exports, invalid and future timestamps, time
  zones, freshness boundaries, ranking with missing values, the sensor-only filter, map styles
  (an estimate is never filled), history gaps not filled, compare-page period labels, the
  3-sensor truth unchanged, the Abbottabad unit test present, `city_status` published.
* P0.3 step 3, `tests/test_forecast_quality.py`: every input group, not-recorded vs unavailable,
  first vs latest versions (with their own inputs, none after the target day), reissues counted
  once, persistence only from what was known at issue time (recorded day, day not over, gaps),
  models and baselines on the same rows, small groups "insufficient", evidence follows the
  bootstrap range, backtest and live apart, no forecast file changed, the open table, and the
  experts' page in English and Urdu.
* P0.3 step 4, same file: a weak city is not hidden by strong ones, lead days never pooled,
  months counted, the 50-forecast boundary, missing persistence dropped, the open table, and the
  page (weakest first, unscored cities named, live results not presented as findings, Urdu).
* P0.3 step 5: `tests/test_forecast_ranges.py`: later data never reaches an earlier check, a bad
  autumn is not hidden by a good summer, the limits, the untouched period never moves a range, a
  range failing on real forecasts is dropped, and the city page (every input state, Urdu).
* P0-2b: dbt unit tests for `sensor_agreement` (a 50/210 pair → disagree, 10/30 → agree because
  the gap is under 30, 150/160 → agree) and `sensor_check` (corroborated, sensors_disagree,
  uncorroborated, no_sensor); `tests/test_daily_alerts.py` for the multiplier: no sensor, one
  sensor, two agreeing, two disagreeing, 3+ sensors and mixed weeks, too few days, a city with no
  complete day, extreme values clamped, old data without the new columns, and an end-to-end
  build where one high sensor cannot raise an alert; `tests/test_provenance.py` for the ranking
  label, the language-proof filter, both languages' texts, and forecast inputs unchanged.

## 7. Known limits

* **Forecast evaluation by input quality (P0.3 step 3).** The backtest's input states are
  reconstructed from today's rebuilt data, not recorded: late sensor data may have filled gaps
  that existed at the time (so the reconstruction likely undercounts bad-input days), and
  rebuilt weather is mostly ERA5 reanalysis, which a live forecast never has. A forecast whose
  target day still has no truth cannot be scored, so the stale groups only contain days when
  truth came back (Faisalabad, stale since 5 Dec, has none). Persistence values come from
  today's truth table. Live results with recorded inputs start on 21 Dec 2026 and are far too
  few; they are kept apart as the prospective period, and nothing was tuned on them.

* The smog alerts still use our forecast for a city even when the city page withholds it as
  stale (P0.3 alert audit: removing it would have lowered Faisalabad's alert against its own
  cross-checked sensors). Since the alert-transparency change, every place that shows such an
  alert value says so: the alert message, `alerts_daily.json` (`forecast_input_*` fields), the
  smog banner, the "Get alerts" page and the city page ("Value used in the smog-alert outlook").
  Whether alerts should use another source for stale cities awaits evidence (a backtest).

* **Calibration age.** The brand corrections were tested against the official monitors whose
  data ends in February 2026. Sensors drift; the corrections have not been re-checked since.
* **One sensor can be wrong.** With 1–2 sensors the peer check has nobody to compare with. The
  city page says how many hours used only 1–2 sensors, and the "1 or 2 sensors" source is named.
  Two sensors that disagree are flagged (section 4), but two that are wrong *in the same way*
  cannot be caught, and a single sensor cannot be checked at all.
  Cities that often rely on 1 sensor: Bahawalpur, Multan, Gujranwala, Hyderabad, Larkana, and
  Abbottabad for part of the time.
* **Distance.** A city's sensors are matched by distance; Abbottabad's main sensor is about 10 km
  from the centre.
* **Estimated cities.** D.I. Khan, Sargodha, Mardan, Kasur (since mid-October 2026) and Turbat had
  no sensor in the last week of the local data; their numbers are model estimates.
* **Hawanama** sensors have no tested correction and are used as reported (`measured`).
* Provenance is per city and hour, not per neighbourhood: a "measured" city value can still differ
  from the air in another part of the city.
