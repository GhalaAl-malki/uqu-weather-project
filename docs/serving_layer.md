# Handover to Student 4: serving layer for the dashboard

Everything the dashboard needs is in the PostgreSQL database `uqu_weather_db`.
The pipeline keeps it up to date automatically (weather and air quality every
hour at minute 5; flood and solar daily at 06:30 Riyadh time), so the
dashboard only needs to **read**. Please do not write to these tables.

## Connecting from Python / Streamlit

Reuse the project's connection helper so the same `.env` settings apply:

```python
import pandas as pd
from sqlalchemy import text
from pipeline.db import get_engine

engine = get_engine()
daily = pd.read_sql(text("SELECT * FROM v_daily_summary ORDER BY day"), engine)
```

For a date filter, pass parameters instead of building the SQL string:

```python
hourly = pd.read_sql(
    text("""SELECT * FROM v_hourly_environment
            WHERE observed_at_local BETWEEN :start AND :end
            ORDER BY observed_at_local"""),
    engine,
    params={"start": start_dt, "end": end_dt},
)
```

To show fresh data, re-query on each page refresh (for example with a short
`st.cache_data(ttl=300)`), because the views always reflect the latest load.

## Views (recommended)

All times in the views are **Asia/Riyadh local time** (UTC+3, no daylight saving).

### `v_hourly_environment` — one row per hour (weather + air quality + solar)

| column | unit | notes |
|---|---|---|
| `location_id`, `location_name` | | from `locations` |
| `observed_at_local` | | hour, Riyadh time |
| `temperature_2m` | °C | |
| `rain`, `precipitation` | mm | rain is part of precipitation |
| `wind_speed_10m` | km/h | |
| `visibility` | m | |
| `pm10`, `pm2_5` | µg/m³ | |
| `solar_radiation` | Wh/m² | usually empty for recent hours (see notes) |

### `v_air_quality_rolling` — rolling 24-hour averages and WHO flags

| column | notes |
|---|---|
| `observed_at_local`, `pm10`, `pm2_5` | hourly values |
| `pm10_change_from_previous_hour` | µg/m³ |
| `pm10_rolling_24h`, `pm2_5_rolling_24h` | mean of the current and previous 23 hours; NULL if fewer than 18 hours available |
| `pm10_above_who_24h`, `pm2_5_above_who_24h` | true when the 24-hour mean exceeds the WHO 2021 guideline (PM10 45 µg/m³, PM2.5 15 µg/m³) |

### `v_daily_summary` — one row per day

| column | notes |
|---|---|
| `day` | local date |
| `weather_hours`, `air_quality_hours`, `solar_hours` | how many hours the day has (24 = complete; today is partial) |
| `temp_min`, `temp_max`, `temp_avg` | °C |
| `precipitation_total` | mm |
| `wind_max` | km/h |
| `visibility_min` | m |
| `pm10_avg`, `pm10_max`, `pm2_5_avg` | µg/m³ |
| `river_discharge` | m³/s (modelled, daily) |
| `solar_kwh_per_m2` | daily solar energy; only for complete 24-hour days |

### `v_pipeline_status` — for a "last updated" panel

One row per dataset: `last_run_status` (`success`, `partial`, `failed`),
`last_run_finished_at`, row counts, `last_run_error`, and
`newest_observation_local` (how recent the data is).

## Notes for labelling the charts

* **Solar data is about three months behind.** NASA POWER publishes hourly solar
  data in monthly batches roughly 92 days late (measured 2026-12-02). Solar
  charts should use `v_daily_summary` or the `solar` table and say so, for
  example "Solar radiation (NASA POWER, ~3-month delay)".
* **Values are model estimates for nearby grid cells**, not station measurements
  at the campus (Open-Meteo grid points are about 3–6 km from the campus).
* **High PM10 values are real dust events**, not errors (347 µg/m³ on 2026-12-01).
* **Attribution:** Open-Meteo data is CC BY 4.0; show "Weather and air quality
  data: Open-Meteo.com" and "Solar data: NASA POWER" on the dashboard.

## Suggested filters (the course requires at least two)

* Date range on `observed_at_local` / `day`.
* Data type: temperature / rain / wind / PM10 / PM2.5 / solar / river discharge.
* Optional: "only hours above the WHO guideline" using the boolean flags.
