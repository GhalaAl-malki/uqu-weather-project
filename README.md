# Weather and Air Quality at UQU — Data Engineering Pipeline

Automated data pipeline that collects weather, air quality, flood and solar
radiation data for the **Umm Al-Qura University Al-Abdiyah campus**
(21.3316° N, 39.9502° E), stores it in PostgreSQL, and serves it to an
interactive dashboard.

Data Engineering course project — Umm Al-Qura University, Computer and Network Engineering.

| Step | Owner | Main files |
|---|---|---|
| 1. Data generation & source containerization | Ghala Al-Malki | `ingest.py`, `Dockerfile`, `test_*.py`, `requirements.txt`, `data/*.csv` |
| 2. Database & storage architecture | Amerah Hassanien | `sql/schema/uqu_weather_schema.sql`, `docs/` (ER diagram) |
| 3–4. Ingestion, orchestration, transformation & validation | Ghala Almasoudi | `pipeline/`, `sql/migrations/`, `tests/`, `tools/` |
| 5. Data serving & interactive dashboard | Retaj Alhazmi | `dashboard/`, `.streamlit/` |

---

## Architecture

```mermaid
flowchart LR
    subgraph Sources
        OM1[Open-Meteo Weather API]
        OM2[Open-Meteo Air Quality API]
        OM3[Open-Meteo Flood API]
        NASA[NASA POWER Hourly API]
    end

    subgraph Pipeline["pipeline/ (Prefect flow 'uqu-etl')"]
        E[extract.py<br/>HTTP + retries]
        T[transform.py<br/>flatten, types, filters]
        V[validate.py + contracts.py + schemas.py<br/>data contracts, Pandera schemas]
        L[load.py<br/>staging + upsert]
    end

    subgraph DB["PostgreSQL uqu_weather_db"]
        TBL[(locations, weather,<br/>air_quality, flood, solar)]
        TRK[(pipeline_runs,<br/>rejected_records)]
        VW[[serving views]]
    end

    OM1 & OM2 & OM3 & NASA --> E --> T --> V
    V -- valid rows --> L --> TBL
    V -- invalid rows --> TRK
    L -- run status --> TRK
    TBL --> VW --> D[Streamlit dashboard<br/>dashboard/app.py]
```

**Flow run:** `ensure_schema → get_locations → process_source × 4` (sources run in parallel).

**Schedules** (two Prefect deployments of the same flow):

| Deployment | Schedule (cron, UTC) | Sources |
|---|---|---|
| `hourly-weather-air-quality` | `5 * * * *` — minute 5 of every hour | weather, air_quality |
| `daily-flood-solar` | `30 3 * * *` — 03:30 UTC = 06:30 Riyadh | flood, solar |

---

## Repository layout

```
pipeline/
  config.py        settings from environment variables (.env)
  db.py            database connection; `python -m pipeline.db` checks it
  migrate.py       applies sql/migrations in order (idempotent)
  extract.py       calls the 4 APIs, retries, returns raw JSON
  contracts.py     data contracts: ranges, nullability, cross-column rules
  transform.py     raw JSON -> tables shaped like the database tables
  schemas.py       Pandera schemas generated from the contracts
  validate.py      applies contracts, splits valid / rejected rows, Pandera gate
  load.py          staging table + ON CONFLICT upsert, run tracking
  run.py           one pipeline run in plain Python
  flows.py         Prefect flow, retries, schedules
  requirements.txt
sql/migrations/
  001_create_pipeline_tables.sql   pipeline_runs, rejected_records
  002_create_serving_views.sql     views for the dashboard
tests/
  fixtures/        real API responses saved on 2026-12-02
  conftest.py, test_transform.py, test_schemas.py   22 unit tests (no internet or DB needed)
tools/
  check_nasa_latency.py            measures NASA POWER publication lag
sql/schema/
  uqu_weather_schema.sql           Step 2 database (pg_dump)
dashboard/
  app.py                           Streamlit dashboard (Step 5)
  requirements.txt, README.md
docs/
  serving_layer.md                 the four serving views, for the dashboard
```

The Step 1 `ingest.py`, `Dockerfile` and `test_*.py` scripts are kept unchanged
as the Step 1 deliverable.

---

## Setup (Windows, PowerShell)

Requirements: Python 3.13, PostgreSQL 18 (with the `uqu_weather_db` database
restored from `sql/schema/uqu_weather_schema.sql`), Git.

```powershell
cd uqu-weather-project
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
pip install -r pipeline\requirements.txt

Copy-Item .env.example .env       # then set DB_PASSWORD in .env
python -m pipeline.db             # check the database connection
python -m pipeline.migrate        # create tracking tables and views
pytest                            # 22 unit tests
```

`.env` is git-ignored, so credentials are never committed.

## Running

```powershell
python -m pipeline.run                          # one run, plain Python
python -m pipeline.flows run                    # one run through Prefect
python -m pipeline.flows run --sources weather  # selected sources only
```

Scheduled operation with the Prefect dashboard (two terminals, both left open):

```powershell
# terminal 1
prefect server start                             # UI at http://127.0.0.1:4200

# terminal 2
prefect config set PREFECT_API_URL=http://127.0.0.1:4200/api
python -m pipeline.flows serve
```

## Dashboard (Step 5)

```powershell
pip install -r dashboard\requirements.txt
streamlit run dashboard\app.py                  # opens http://localhost:8501
```

The dashboard reads the four serving views and refreshes every two minutes.
See `dashboard/README.md` for details.

---

## Key design decisions

* **Idempotent loads.** Rows are copied to a temporary staging table and merged
  with `INSERT … ON CONFLICT (location_id, observed_at) DO UPDATE`, using the
  UNIQUE constraints from Step 2. Re-running the same data inserts and updates
  nothing. `COALESCE` prevents a later NULL from erasing a known value, and
  `IS DISTINCT FROM` skips unchanged rows. `RETURNING (xmax = 0)` gives exact
  inserted/updated counts.
* **Overlapping windows.** Each run re-fetches recent history (2 days weather
  and air quality, 7 days flood, 150 days solar), so revised values replace
  earlier forecast values automatically.
* **Data contracts enforced with Pandera.** `contracts.py` holds every rule
  once (ranges, NOT NULL, units, rain ≤ precipitation, PM2.5 ≤ PM10).
  `validate.py` uses it to reject bad rows with a reason, and `schemas.py`
  turns the same rules into Pandera `DataFrameSchema`s that every loadable
  batch must pass (`python -m pipeline.schemas` prints them).
* **Two failure types.** A change in a response's structure or units stops the
  batch (`SchemaError`); invalid individual rows are stored in
  `rejected_records` with the reason, and the remaining rows still load.
* **Two retry layers.** Fast HTTP retries (up to 3 attempts, waiting 1 s then 2 s;
  `Retry-After` honoured for HTTP 429) inside extract, then Prefect task retries (2 × 60 s). Client
  errors such as HTTP 400 are not retried.
* **Job tracking.** Every source run is a row in `pipeline_runs` (status, row
  counts, error message, request URL).
* **Single source of truth.** Campus coordinates are read from the `locations`
  table; adding a location needs no code change.

## Data quality and provenance findings

1. NASA POWER hourly data defaults to Local Solar Time; requests now use
   `time-standard=UTC`, verified by the radiation peak at 12:00 Riyadh time.
2. NASA POWER hourly solar data lags real time by about 92 days (measured
   2026-12-02 with `tools/check_nasa_latency.py`) and appears to be published in
   monthly batches; unpublished hours carry the fill value `-999`.
3. Open-Meteo responses include future forecast hours; only hours up to the
   current time are stored.
4. Earlier stored values are revised by the source (24 weather and 24 air-quality
   hours from Step 1 were corrected on the first pipeline run).
5. Each API snaps the campus to a different model grid cell (about 3–6 km away).
6. Timestamp conventions differ: weather and air quality in Riyadh local time,
   solar in UTC, flood as GMT dates.
7. Flood river discharge is modelled for a grid cell in an arid area
   (0.03–0.16 m³/s observed), not a gauge measurement.
8. Extreme values occur in the real data (PM10 347 µg/m³ on 2026-12-01, consistent
   with a dust episode); validation limits are wide enough to keep them.

## Data sources and licences

* Open-Meteo Weather, Air Quality and Flood APIs — https://open-meteo.com.
  Free API for non-commercial use: fewer than 10,000 calls per day, 5,000 per
  hour and 600 per minute; data licensed CC BY 4.0, attribution required
  (https://open-meteo.com/en/terms). This pipeline makes about 50 calls per day
  (3 Open-Meteo sources: 2 hourly + 1 daily, plus 1 daily NASA call).
* NASA POWER Hourly API — https://power.larc.nasa.gov
