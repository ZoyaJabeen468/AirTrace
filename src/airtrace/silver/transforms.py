"""Bronze -> Silver transformations (Chapter 1, Module 3 FE-1 to FE-3).

Every function takes Spark DataFrames and returns a DataFrame. There's no
file reading or writing in here, so each step can be tested with a tiny
hand-made table. Reading and writing live in `build.py`.

Overview:
    parse_open_meteo     nested JSON (one array per variable) -> one row per city-hour
    split_analysis_forecast   past hours = "observed" series; future hours = forecasts
    deduplicate          overlapping fetches -> exactly one row per key (FE-2)
    complete_hourly      add rows for missing hours, interpolate short gaps (FE-2)
    parse_firms          CSV fire detections -> standard columns and units (FE-1)
    fires_near_cities    geospatial join: distance + bearing to each city (FE-3)
    parse_openaq_*       ground-sensor JSON -> one row per sensor-hour
"""

from __future__ import annotations

from pyspark.errors import AnalysisException
from pyspark.sql import Column, DataFrame, Window
from pyspark.sql import functions as F

EARTH_RADIUS_KM = 6371.0


def opt(df: DataFrame, path: str, dtype: str = "string") -> Column:
    """`path` if that (nested) field exists in `df`, otherwise a typed null.

    Real API responses often leave fields out. Spark infers the schema from
    the data it reads, so a field that never appears doesn't exist at all,
    and referring to it would crash the whole job.
    """
    try:
        df.select(path)  # analysis only, no data is read
        return F.col(path).cast(dtype)
    except AnalysisException:
        return F.lit(None).cast(dtype)


# ---------------------------------------------------------------- Open-Meteo


def parse_open_meteo(raw: DataFrame, product: str) -> DataFrame:
    """Flatten Open-Meteo responses into one row per (city, hour, fetch).

    Bronze shape: {_meta: {fetched_at, request: {city_codes}}, response: [ {hourly:
    {time: [...], pm2_5: [...], ...}} per city ]}. The values are parallel arrays.
    `arrays_zip` pairs them element by element, then `explode` turns each element
    into its own row. The city comes from the array *position* (`posexplode`),
    because the request listed the cities in that order.
    """
    hourly_type = raw.schema["response"].dataType.elementType["hourly"].dataType
    fields = [f.name for f in hourly_type.fields]
    variables = [f for f in fields if f != "time"]

    per_city = raw.select(
        F.to_timestamp("_meta.fetched_at").alias("fetched_at"),
        F.col("_meta.request.city_codes").alias("codes"),
        F.posexplode("response").alias("idx", "loc"),
    ).select("fetched_at", F.col("codes")[F.col("idx")].alias("city_code"), "loc.hourly")

    zipped = F.arrays_zip(*[F.col(f"hourly.{f}").alias(f) for f in fields])
    rows = per_city.select("fetched_at", "city_code", F.explode(zipped).alias("h"))
    return rows.select(
        "city_code",
        F.to_timestamp("h.time", "yyyy-MM-dd'T'HH:mm").alias("ts_utc"),
        "fetched_at",
        *[F.col(f"h.{v}").cast("double").alias(v) for v in variables],
        F.lit(product).alias("product"),
    )


def split_analysis_forecast(df: DataFrame) -> tuple[DataFrame, DataFrame]:
    """Past hours (at or before the fetch time) vs future hours (forecasts).

    Forecast rows get `issued_at` (the fetch time) and `lead_hours`, i.e. how
    far ahead the forecast was made. The forecast scorecard (Module 7) needs both.
    """
    analysis = df.where(F.col("ts_utc") <= F.col("fetched_at"))
    forecasts = (
        df.where(F.col("ts_utc") > F.col("fetched_at"))
        .withColumnRenamed("ts_utc", "valid_ts")
        .withColumnRenamed("fetched_at", "issued_at")
        .withColumn(
            "lead_hours",
            F.ceil((F.unix_timestamp("valid_ts") - F.unix_timestamp("issued_at")) / 3600).cast(
                "int"
            ),
        )
    )
    return analysis, forecasts


def deduplicate(df: DataFrame, keys: list[str], order_by: list[Column]) -> DataFrame:
    """Keep exactly one row per `keys`: the first one according to `order_by`.

    Bronze fetches overlap on purpose (each run re-fetches 3 days), so the
    same hour arrives several times. A window function ranks the copies, and
    the best one wins. That is the classic "latest record wins" deduplication.
    """
    w = Window.partitionBy(*keys).orderBy(*order_by)
    return df.withColumn("_rn", F.row_number().over(w)).where("_rn = 1").drop("_rn")


def complete_hourly(
    df: DataFrame, key: str, value_cols: list[str], max_gap_hours: int = 3
) -> DataFrame:
    """Make every hour explicit, then fill short gaps by linear interpolation.

    1. Build a complete hourly **grid** per `key` (first to last hour) and left-join
       the data onto it, so missing hours become visible rows instead of silent holes.
    2. For each variable, a gap of up to `max_gap_hours` is filled with a straight
       line between the known values on both sides. Longer gaps stay empty:
       guessing 10 hours of smog would invent data.
    3. Flags: `is_missing` (no data at all for that hour, even after filling) and
       `is_imputed` (at least one value was interpolated). Downstream users can
       always tell real values from estimated ones.
    """
    bounds = df.groupBy(key).agg(F.min("ts_utc").alias("t0"), F.max("ts_utc").alias("t1"))
    grid = bounds.select(
        key, F.explode(F.sequence("t0", "t1", F.expr("interval 1 hour"))).alias("ts_utc")
    )
    full = grid.join(df, [key, "ts_utc"], "left")

    # On a complete hourly grid, a fillable gap's known neighbours are at most
    # `max_gap_hours` rows away, so the window only needs to look that far.
    # (An unbounded window would scan every later hour for every row: O(n²).)
    ordered = Window.partitionBy(key).orderBy("ts_utc")
    before = ordered.rowsBetween(-max_gap_hours, 0)
    after = ordered.rowsBetween(0, max_gap_hours)
    t = F.unix_timestamp("ts_utc")

    out = full
    for v in value_cols:
        out = out.withColumn(f"_was_null_{v}", F.col(v).isNull())
    for v in value_cols:
        known_t = F.when(F.col(v).isNotNull(), t)
        prev_v, prev_t = F.last(v, True).over(before), F.last(known_t, True).over(before)
        next_v, next_t = F.first(v, True).over(after), F.first(known_t, True).over(after)
        span_h = (next_t - prev_t) / 3600
        frac = (t - prev_t) / (next_t - prev_t)
        out = out.withColumn(
            v,
            F.when(
                F.col(v).isNull()
                & prev_t.isNotNull()
                & next_t.isNotNull()
                & (span_h <= max_gap_hours + 1),
                prev_v + (next_v - prev_v) * frac,
            ).otherwise(F.col(v)),
        )
    # imputed = some value was empty before and has a number now
    filled = _any([F.col(f"_was_null_{v}") & F.col(v).isNotNull() for v in value_cols])
    return (
        out.withColumn("is_missing", _all([F.col(v).isNull() for v in value_cols]))
        .withColumn("is_imputed", filled)
        .drop(*[f"_was_null_{v}" for v in value_cols])
    )


def _all(conds: list[Column]) -> Column:
    out = conds[0]
    for c in conds[1:]:
        out = out & c
    return out


def _any(conds: list[Column]) -> Column:
    out = conds[0]
    for c in conds[1:]:
        out = out | c
    return out


# ---------------------------------------------------------------- NASA FIRMS

FIRMS_FILE_RE = r"(VIIRS_[A-Z0-9]+|MODIS)_(SP|NRT)__"


def parse_firms(raw: DataFrame, kind: str) -> DataFrame:
    """Standardise FIRMS CSV rows (`kind` = "viirs" or "modis").

    The two instruments use different column names and confidence scales:
      * VIIRS: brightness in `bright_ti4`; confidence l / n / h
      * MODIS: brightness in `brightness`; confidence 0-100 (NASA's bands:
        <30 low, 30-79 nominal, >=80 high)
    Both are mapped to the same columns, so the rest of the pipeline treats
    every fire the same way. `raw` must include `file_path` (the source file).
    """
    if kind == "viirs":
        brightness = F.col("bright_ti4").cast("double")
        confidence = (
            F.when(F.col("confidence") == "l", "low")
            .when(F.col("confidence") == "n", "nominal")
            .when(F.col("confidence") == "h", "high")
        )
    else:
        brightness = F.col("brightness").cast("double")
        c = F.col("confidence").cast("int")
        confidence = F.when(c < 30, "low").when(c < 80, "nominal").otherwise("high")

    acq_ts = F.to_timestamp(
        F.concat_ws(" ", "acq_date", F.lpad(F.col("acq_time").cast("string"), 4, "0")),
        "yyyy-MM-dd HHmm",
    )
    df = raw.select(
        F.regexp_extract("file_path", FIRMS_FILE_RE, 1).alias("instrument"),
        F.regexp_extract("file_path", FIRMS_FILE_RE, 2).alias("product"),
        F.col("satellite"),
        acq_ts.alias("acq_ts_utc"),
        F.col("latitude").cast("double").alias("lat"),
        F.col("longitude").cast("double").alias("lon"),
        F.col("frp").cast("double").alias("frp_mw"),
        brightness.alias("brightness_k"),
        confidence.alias("confidence"),
        F.col("daynight"),
        F.col("file_path"),
    )
    fire_id = F.substring(
        F.sha2(
            F.concat_ws("|", "instrument", F.round("lat", 4), F.round("lon", 4), "acq_ts_utc"), 256
        ),
        1,
        16,
    )
    return df.withColumn("fire_id", fire_id).withColumn(
        "acq_month", F.date_format("acq_ts_utc", "yyyy-MM")
    )


def dedup_fires(df: DataFrame) -> DataFrame:
    """Same detection from several files: prefer the refined SP archive over NRT."""
    priority = F.when(F.col("product") == "SP", 0).otherwise(1)
    return deduplicate(df, ["fire_id"], [priority, F.col("file_path").desc()]).drop("file_path")


def haversine_km(lat1: Column, lon1: Column, lat2: Column, lon2: Column) -> Column:
    """Great-circle distance: the shortest path along the Earth's surface."""
    p1, p2 = F.radians(lat1), F.radians(lat2)
    dlat, dlon = p2 - p1, F.radians(lon2) - F.radians(lon1)
    a = F.sin(dlat / 2) ** 2 + F.cos(p1) * F.cos(p2) * F.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * F.asin(F.sqrt(a))


def bearing_deg(lat1: Column, lon1: Column, lat2: Column, lon2: Column) -> Column:
    """Compass direction from point 1 to point 2 (0 = north, 90 = east)."""
    p1, p2 = F.radians(lat1), F.radians(lat2)
    dlon = F.radians(lon2) - F.radians(lon1)
    y = F.sin(dlon) * F.cos(p2)
    x = F.cos(p1) * F.sin(p2) - F.sin(p1) * F.cos(p2) * F.cos(dlon)
    return (F.degrees(F.atan2(y, x)) + 360) % 360


def fires_near_cities(fires: DataFrame, cities: DataFrame, max_km: float = 300) -> DataFrame:
    """FE-3: pair every fire with every city within `max_km`.

    * `broadcast(cities)`: the 20-row city table is copied to every worker, so
      the big fire table never has to be shuffled (a **broadcast join**).
    * A cheap lat/lon box filter runs first, so the expensive trigonometry only
      runs on candidate pairs.
    * `bearing_deg` is the direction *from the city to the fire*. In Module 6
      it's compared with the wind direction (which meteorology reports as the
      direction the wind comes *from*): a fire is **upwind** when the two match.
    """
    box_deg = max_km / 100  # 1° of latitude ≈ 111 km, so this box is slightly larger
    pairs = fires.crossJoin(F.broadcast(cities)).where(
        (F.abs(F.col("lat") - F.col("city_lat")) <= box_deg)
        & (F.abs(F.col("lon") - F.col("city_lon")) <= box_deg * 1.3)
    )
    dist = haversine_km(F.col("city_lat"), F.col("city_lon"), F.col("lat"), F.col("lon"))
    bear = bearing_deg(F.col("city_lat"), F.col("city_lon"), F.col("lat"), F.col("lon"))
    out = pairs.withColumn("distance_km", dist).where(F.col("distance_km") <= max_km)
    return out.select(
        "fire_id",
        "city_code",
        "acq_ts_utc",
        "acq_month",
        F.round("distance_km", 2).alias("distance_km"),
        F.round(bear, 1).alias("bearing_deg"),
        F.when(F.col("distance_km") <= 50, "0-50")
        .when(F.col("distance_km") <= 100, "50-100")
        .otherwise("100-300")
        .alias("distance_band"),
        "frp_mw",
        "confidence",
        "instrument",
    )


# ---------------------------------------------------------------- OpenAQ


def _openaq_hour_cols(df: DataFrame, x: str) -> list[Column]:
    return [
        F.to_timestamp(F.col(f"{x}.period.datetimeFrom.utc")).alias("ts_utc"),
        F.col(f"{x}.value").cast("double").alias("pm2_5"),
        F.col(f"{x}.parameter.units").alias("units"),
        opt(df, f"{x}.coverage.percentComplete", "double").alias("coverage_pct"),
    ]


def parse_openaq_live(raw: DataFrame) -> DataFrame:
    """Live `sensor_hours` files: response = [{sensor_id, location_id, status, body}]."""
    r = raw.select(
        F.to_timestamp("_meta.fetched_at").alias("fetched_at"), F.explode("response").alias("r")
    ).where(F.col("r.status") == "ok")
    x = r.select(
        "fetched_at",
        F.col("r.sensor_id").cast("long").alias("sensor_id"),
        F.col("r.location_id").cast("long").alias("location_id"),
        F.explode("r.body.results").alias("x"),
    )
    return x.select("sensor_id", "location_id", "fetched_at", *_openaq_hour_cols(x, "x"))


def parse_openaq_history(raw: DataFrame) -> DataFrame:
    """Backfill files: response = {results: [...]}; the sensor id is in the request path."""
    x = raw.select(
        F.to_timestamp("_meta.fetched_at").alias("fetched_at"),
        F.regexp_extract("_meta.request.path", r"/sensors/(\d+)/", 1)
        .cast("long")
        .alias("sensor_id"),
        F.col("_meta.request.location_id").cast("long").alias("location_id"),
        F.explode("response.results").alias("x"),
    )
    return x.select("sensor_id", "location_id", "fetched_at", *_openaq_hour_cols(x, "x"))


def clean_openaq(hours: DataFrame) -> DataFrame:
    """Keep µg/m³ PM2.5, drop physically impossible negatives, one row per sensor-hour."""
    valid = hours.where(F.col("units") == "µg/m³").where(F.col("pm2_5") >= 0)
    out = deduplicate(valid, ["sensor_id", "ts_utc"], [F.col("fetched_at").desc()])
    return out.drop("units").withColumn("year", F.year("ts_utc"))


def parse_openaq_sensors(
    raw_locations: DataFrame, cities: DataFrame, max_km: float = 25
) -> DataFrame:
    """One row per PM2.5 sensor with its station details and nearest monitored city.

    A sensor belongs to a city if it's within `max_km` of the city centre;
    otherwise `city_code` is null (still kept, just not linked to a city).
    """
    loc = raw_locations.select(
        F.to_timestamp("_meta.fetched_at").alias("fetched_at"), F.explode("response").alias("l")
    )
    loc = deduplicate(
        loc.withColumn("location_id", F.col("l.id").cast("long")),
        ["location_id"],
        [F.col("fetched_at").desc()],
    )
    sensors = loc.select(
        "location_id",
        opt(loc, "l.name").alias("location_name"),
        opt(loc, "l.locality").alias("locality"),
        F.col("l.coordinates.latitude").cast("double").alias("lat"),
        F.col("l.coordinates.longitude").cast("double").alias("lon"),
        opt(loc, "l.provider.name").alias("provider"),
        # OpenAQ switched these names to snake_case on 12 Dec 2026: read either one
        F.coalesce(opt(loc, "l.is_monitor", "boolean"), opt(loc, "l.isMonitor", "boolean")).alias(
            "is_monitor"
        ),
        F.to_timestamp(
            F.coalesce(opt(loc, "l.datetime_first.utc"), opt(loc, "l.datetimeFirst.utc"))
        ).alias("first_seen_utc"),
        F.to_timestamp(
            F.coalesce(opt(loc, "l.datetime_last.utc"), opt(loc, "l.datetimeLast.utc"))
        ).alias("last_seen_utc"),
        F.explode("l.sensors").alias("s"),
    ).where(F.col("s.parameter.name") == "pm25")
    sensors = sensors.withColumn("sensor_id", F.col("s.id").cast("long")).drop("s")

    dist = haversine_km(F.col("lat"), F.col("lon"), F.col("city_lat"), F.col("city_lon"))
    paired = sensors.crossJoin(F.broadcast(cities.select("city_code", "city_lat", "city_lon")))
    paired = paired.withColumn("distance_to_city_km", F.round(dist, 2))
    nearest = deduplicate(paired, ["sensor_id"], [F.col("distance_to_city_km").asc()])
    return nearest.select(
        "sensor_id",
        "location_id",
        "location_name",
        "locality",
        "lat",
        "lon",
        "provider",
        "is_monitor",
        "first_seen_utc",
        "last_seen_utc",
        F.when(F.col("distance_to_city_km") <= max_km, F.col("city_code")).alias("city_code"),
        "distance_to_city_km",
    )
