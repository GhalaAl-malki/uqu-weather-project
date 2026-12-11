-- ============================================================================
-- Migration 002: serving views for the dashboard (Retaj Alhazmi)
--
-- Views are saved SQL queries: they store no data of their own and always
-- show the current contents of the tables, so newly ingested rows appear in
-- the dashboard automatically. Retaj Alhazmi can read these views with simple
-- SELECTs instead of re-writing joins and window functions in Python.
--
--   v_hourly_environment   one row per local hour: weather + air quality +
--                          solar joined together (multi-source join)
--   v_air_quality_rolling  rolling 24-hour PM averages and WHO guideline
--                          flags (window functions)
--   v_daily_summary        one row per day: daily statistics from all four
--                          sources (aggregation + joins)
--   v_pipeline_status      latest run of every dataset and how fresh each
--                          dataset is (for a "last updated" panel)
--
-- CREATE OR REPLACE makes the file idempotent: re-running it is safe.
-- All local times are Asia/Riyadh (UTC+3, no daylight saving time).
-- ============================================================================


-- ---------------------------------------------------------------------------
-- 1. Hourly view: join the three hourly sources on location and hour.
--    weather and air_quality store local time (timestamp without time zone);
--    solar stores timestamptz in UTC, so it is converted to Riyadh local time
--    before joining. LEFT JOINs keep every weather hour even when another
--    source has no value for it (for example solar, which lags ~3 months).
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW public.v_hourly_environment AS
SELECT
    l.location_id,
    l.location_name,
    w.observed_at                          AS observed_at_local,
    w.temperature_2m,
    w.rain,
    w.precipitation,
    w.wind_speed_10m,
    w.visibility,
    aq.pm10,
    aq.pm2_5,
    s.solar_radiation
FROM public.weather w
JOIN public.locations l
  ON l.location_id = w.location_id
LEFT JOIN public.air_quality aq
  ON aq.location_id = w.location_id
 AND aq.observed_at = w.observed_at
LEFT JOIN public.solar s
  ON s.location_id = w.location_id
 AND (s.observed_at AT TIME ZONE 'Asia/Riyadh') = w.observed_at;


-- ---------------------------------------------------------------------------
-- 2. Rolling air quality: window functions over time.
--    RANGE ... INTERVAL '23 hours' PRECEDING averages the current hour and
--    the 23 hours before it, using real timestamps, so a missing hour does
--    not shift the window. The average is only reported when at least 18 of
--    the 24 hours are present (75 percent completeness), a common data-quality
--    convention for daily air-quality averages.
--    WHO 2021 air quality guidelines (24-hour mean): PM2.5 15 ug/m3, PM10 45 ug/m3.
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW public.v_air_quality_rolling AS
WITH windowed AS (
    SELECT
        aq.location_id,
        aq.observed_at,
        aq.pm10,
        aq.pm2_5,
        count(aq.pm10) OVER w24 AS pm10_hours_in_window,
        avg(aq.pm10)   OVER w24 AS pm10_avg_raw,
        count(aq.pm2_5) OVER w24 AS pm2_5_hours_in_window,
        avg(aq.pm2_5)  OVER w24 AS pm2_5_avg_raw,
        aq.pm10 - lag(aq.pm10) OVER (PARTITION BY aq.location_id ORDER BY aq.observed_at)
            AS pm10_change_from_previous_hour
    FROM public.air_quality aq
    WINDOW w24 AS (
        PARTITION BY aq.location_id
        ORDER BY aq.observed_at
        RANGE BETWEEN INTERVAL '23 hours' PRECEDING AND CURRENT ROW
    )
)
SELECT
    location_id,
    observed_at AS observed_at_local,
    pm10,
    pm2_5,
    pm10_change_from_previous_hour,
    pm10_hours_in_window,
    CASE WHEN pm10_hours_in_window  >= 18 THEN round(pm10_avg_raw, 2)  END AS pm10_rolling_24h,
    CASE WHEN pm2_5_hours_in_window >= 18 THEN round(pm2_5_avg_raw, 2) END AS pm2_5_rolling_24h,
    CASE WHEN pm10_hours_in_window  >= 18 THEN pm10_avg_raw  > 45 END AS pm10_above_who_24h,
    CASE WHEN pm2_5_hours_in_window >= 18 THEN pm2_5_avg_raw > 15 END AS pm2_5_above_who_24h
FROM windowed;


-- ---------------------------------------------------------------------------
-- 3. Daily summary: aggregate each hourly source per local day, then join
--    the daily sources. Each source is aggregated separately first, so a day
--    missing from one source does not remove it from the others (FULL JOIN).
--    Hourly solar values are Wh/m2 per hour; their daily sum / 1000 gives
--    kWh/m2 per day, reported only for days with all 24 hours (a partial
--    day would look like a dark day). The *_hours columns show how complete
--    each day is. Flood dates are as published by the API (GMT dates).
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW public.v_daily_summary AS
WITH w AS (
    SELECT location_id,
           observed_at::date                  AS day,
           count(*)                           AS weather_hours,
           round(min(temperature_2m), 2)      AS temp_min,
           round(max(temperature_2m), 2)      AS temp_max,
           round(avg(temperature_2m), 2)      AS temp_avg,
           round(sum(precipitation), 2)       AS precipitation_total,
           round(max(wind_speed_10m), 2)      AS wind_max,
           round(min(visibility), 2)          AS visibility_min
    FROM public.weather
    GROUP BY location_id, observed_at::date
),
aq AS (
    SELECT location_id,
           observed_at::date                  AS day,
           count(*)                           AS air_quality_hours,
           round(avg(pm10), 2)                AS pm10_avg,
           round(max(pm10), 2)                AS pm10_max,
           round(avg(pm2_5), 2)               AS pm2_5_avg
    FROM public.air_quality
    GROUP BY location_id, observed_at::date
),
s AS (
    SELECT location_id,
           (observed_at AT TIME ZONE 'Asia/Riyadh')::date            AS day,
           count(solar_radiation)                                     AS solar_hours,
           -- a daily total is only meaningful for a complete day (24 hours)
           CASE WHEN count(solar_radiation) = 24
                THEN round(sum(solar_radiation) / 1000, 3) END        AS solar_kwh_per_m2
    FROM public.solar
    GROUP BY location_id, (observed_at AT TIME ZONE 'Asia/Riyadh')::date
)
SELECT
    coalesce(w.location_id, aq.location_id, f.location_id, s.location_id) AS location_id,
    coalesce(w.day, aq.day, f.observed_date, s.day)                       AS day,
    w.weather_hours, w.temp_min, w.temp_max, w.temp_avg,
    w.precipitation_total, w.wind_max, w.visibility_min,
    aq.air_quality_hours, aq.pm10_avg, aq.pm10_max, aq.pm2_5_avg,
    f.river_discharge,
    s.solar_hours, s.solar_kwh_per_m2
FROM w
FULL JOIN aq
  ON aq.location_id = w.location_id AND aq.day = w.day
FULL JOIN public.flood f
  ON f.location_id = coalesce(w.location_id, aq.location_id)
 AND f.observed_date = coalesce(w.day, aq.day)
FULL JOIN s
  ON s.location_id = coalesce(w.location_id, aq.location_id, f.location_id)
 AND s.day = coalesce(w.day, aq.day, f.observed_date);


-- ---------------------------------------------------------------------------
-- 4. Pipeline status: the latest run of each dataset (DISTINCT ON keeps the
--    newest row per dataset) plus the newest observation stored for it.
--    Lets the dashboard show "last updated" and "data available up to".
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW public.v_pipeline_status AS
WITH latest_run AS (
    SELECT DISTINCT ON (dataset, location_id)
           dataset, location_id, run_id, status, started_at, finished_at,
           rows_inserted, rows_updated, rows_rejected, error_message
    FROM public.pipeline_runs
    ORDER BY dataset, location_id, started_at DESC
),
freshness AS (
    SELECT 'weather' AS dataset, location_id,
           max(observed_at)::text AS newest_observation_local
      FROM public.weather GROUP BY location_id
    UNION ALL
    SELECT 'air_quality', location_id, max(observed_at)::text
      FROM public.air_quality GROUP BY location_id
    UNION ALL
    SELECT 'flood', location_id, max(observed_date)::text
      FROM public.flood GROUP BY location_id
    UNION ALL
    SELECT 'solar', location_id, max(observed_at AT TIME ZONE 'Asia/Riyadh')::text
      FROM public.solar WHERE solar_radiation IS NOT NULL GROUP BY location_id
)
SELECT r.dataset,
       r.location_id,
       r.status          AS last_run_status,
       r.finished_at     AS last_run_finished_at,
       r.rows_inserted   AS last_run_rows_inserted,
       r.rows_updated    AS last_run_rows_updated,
       r.rows_rejected   AS last_run_rows_rejected,
       r.error_message   AS last_run_error,
       f.newest_observation_local
FROM latest_run r
LEFT JOIN freshness f
  ON f.dataset = r.dataset AND f.location_id = r.location_id;
