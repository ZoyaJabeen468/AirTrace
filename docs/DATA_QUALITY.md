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
untouched. Only the displayed value and the labels changed. One knock-on effect: when a city
has no forecast, the daily smog alerts correct its CAMS value with "our number ÷ raw CAMS" over
recent days (`daily_alerts.cams_ratio`). For cities with 1–2 sensors "our number" now follows
those sensors, so that correction moves a little towards the sensors.

## 4. Freshness

Measured from the **observation's own timestamp** (`last_sensor_reading_utc`), not from when the
page is opened or when the pipeline ran.

| Level | Age of the newest sensor reading | Why |
|---|---|---|
| Fresh | ≤ 16 h | The pipeline runs every 12 h and sensor data lags about 3 h |
| Delayed | ≤ 28 h | One run was missed |
| Old (stale) | ≤ 7 days | |
| No recent reading | > 7 days, missing, or more than 1 h in the future (invalid) | |

The site-wide "data is X hours old" warning (Fix 5) is unchanged.

## 5. Tests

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

## 6. Known limits

* **Calibration age.** The brand corrections were tested against the official monitors whose
  data ends in February 2026. Sensors drift; the corrections have not been re-checked since.
* **One sensor can be wrong.** With 1–2 sensors the peer check has nobody to compare with. The
  city page says how many hours used only 1–2 sensors, and the "1 or 2 sensors" source is named.
  Cities that often rely on 1 sensor: Bahawalpur, Multan, Gujranwala, Hyderabad, Larkana, and
  Abbottabad for part of the time.
* **Distance.** A city's sensors are matched by distance; Abbottabad's main sensor is about 10 km
  from the centre.
* **Estimated cities.** D.I. Khan, Sargodha, Mardan, Kasur (since mid-October 2026) and Turbat had
  no sensor in the last week of the local data; their numbers are model estimates.
* **Hawanama** sensors have no tested correction and are used as reported (`measured`).
* Provenance is per city and hour, not per neighbourhood: a "measured" city value can still differ
  from the air in another part of the city.
