# Step 1: Data Generation & Source Containerization

## Overview
This stage prepares, validates, and containerizes the external data sources for the **Weather and Air Quality at UQU** project at **Umm Al-Qura University (Al-Abdiyah Campus, Makkah)** using coordinates `21.3316027° N, 39.9502219° E` retrieved from **Google Maps**. It ensures reliable ingestion, cleaning, and CSV export for weather, air quality, flash floods, and solar radiation prior to PostgreSQL storage and analysis.

## Repository Scripts & Structure
- `test_weather.py` – Initial validation script for Open-Meteo Weather API.
- `test_air_quality.py` – Initial validation script for Open-Meteo Air Quality API.
- `test_flood.py` – Initial validation script for Open-Meteo Flood API.
- `test_nasa_power.py` – Initial near-real-time validation script for NASA POWER API.
- `test_nasa_power2.py` – Historical window validation script confirming NASA POWER spatial availability.
- `ingest.py` – Unified production ingestion script that fetches, cleans, deduplicates, and exports all four datasets to `data/`.
- `Dockerfile` & `requirements.txt` – Container configuration built on `python:3.11-slim`.
- `data/` – Output directory containing `weather.csv`, `air_quality.csv`, `flood.csv`, and `solar.csv`.

 ## Technologies Used
 Python 3.11 (python:3.11-slim)   
 Requests   
 Pandas   
 Docker   
 Git & GitHub   

## Workflow & Completed Tasks

### 1. Open-Meteo Weather API (`test_weather.py`)
- Queried `https://api.open-meteo.com/v1/forecast` using `requests` and `pandas`.
- Collected hourly meteorological variables (`temperature_2m` in `°C`, `rain` in `mm`, `precipitation` in `mm`, `wind_speed_10m` in `km/h`, and `visibility` in `m`) localized to `Asia/Riyadh`.
- Verified ISO 8601 timestamp consistency and `0` missing values across all columns.

### 2. Open-Meteo Air Quality API (`test_air_quality.py`)
- Queried `https://air-quality-api.open-meteo.com/v1/air-quality` for hourly particulate matter observations localized to `Asia/Riyadh`.
- Extracted `pm10` (`μg/m³`) and `pm2_5` (`μg/m³`) with `0` missing values across all columns.

### 3. Open-Meteo Flood API & NASA POWER (`test_flood.py`, `test_nasa_power.py`, `test_nasa_power2.py`)
- **Open-Meteo Flood API** (`https://flood-api.open-meteo.com/v1/flood`): Validated daily `river_discharge` (`m³/s`) over a 6-day period (`2026-11-25` to `2026-11-30`) with `0` missing values.
- **NASA POWER API** (`https://power.larc.nasa.gov/api/temporal/hourly/point`): Tested hourly solar radiation (`Wh/m²`) aligned with `Asia/Riyadh` (`+03:00`). While near-real-time queries (`test_nasa_power.py`) returned `-999.0` sentinel placeholders due to processing lag, querying a historical window (`2025-07-01` to `2025-07-05` in `test_nasa_power2.py`) returned `120` valid hourly readings (`0` missing values), confirming full site coverage.

### 4. Location Availability Verification
- Extracted the target coordinates for Al-Abdiyah, Makkah (`21.3316027° N, 39.9502219° E`) from **Google Maps** and verified that all four endpoints return valid measurements for this location.

### 5. Update Frequency, Rate Limits & Data Reliability
- **Update Frequency:** Hourly updates for weather, air quality, and solar radiation; daily updates for river discharge.
- **Rate Limits & Request Control:** Requests are grouped by variable, executed at controlled intervals, and deduplicated to comply with API rate limits and avoid HTTP `429` errors or timeouts.
- **Reliability Risks & Cleaning:** Addressed NASA POWER `-999.0` missing-value placeholders, near-real-time processing lag, spatial grid approximation for Al-Abdiyah, and intermittent network errors using `pandas` to convert sentinel values to `NaN`, validate ranges, and remove duplicates before export.

### 6. Data Cleaning & CSV Export
- Cleaned invalid or missing placeholder values (such as `-999.0` in NASA POWER) and removed duplicate records across the collected datasets.
- Verified column consistency and exported the cleaned datasets into `data/weather.csv`, `data/air_quality.csv`, `data/flood.csv`, and `data/solar.csv`.

### 7. Containerizing the Data Collection Service (`Dockerfile` & `ingest.py`)
- Containerized `ingest.py` with `requirements.txt` on a `python:3.11-slim` base image for reproducible execution across the team.
- Mounted the local `data/` directory into the container (`-v "${PWD}/data:/app/data"`) so generated CSV files persist directly on the host machine.

**Build & Run Commands:**
```powershell
docker build -t uqu-weather-ingest .
docker run --rm -v "${PWD}/data:/app/data" uqu-weather-ingest
```

## **8. Data Sources & Output Documentation**

| Source / API | Output File | Covered Data | Temporal Resolution | Row Count (Latest Run) |
| :--- | :--- | :--- | :--- | :--- |
| Open-Meteo Weather API | `data/weather.csv` | Weather and meteorological data for Al-Abdiyah (°C, mm, km/h, m) | Hourly (Asia/Riyadh) | 96 rows |
| Open-Meteo Air Quality API | `data/air_quality.csv` | Air quality indicators (pm10, pm2_5 in µg/m³) | Hourly (Asia/Riyadh) | 96 rows |
| Open-Meteo Flood API | `data/flood.csv` | Flood risk indicators and hydrological discharge (m³/s) | Daily | 6 rows |
| NASA POWER API | `data/solar.csv` | Solar radiation (Wh/m²) | Hourly (+03:00) | 96 rows |

**Console Output (`ingest.py`):**
```text
[OK] weather: 96 rows -> data\weather.csv
[OK] air_quality: 96 rows -> data\air_quality.csv
[OK] flood: 6 rows -> data\flood.csv
[OK] solar: 96 rows -> data\solar.csv
```

## References:

Open-Meteo Weather API: https://api.open-meteo.com/v1/forecast

Open-Meteo Air Quality API: https://air-quality-api.open-meteo.com/v1/air-quality

Open-Meteo Flood API: https://flood-api.open-meteo.com/v1/flood

NASA POWER API: https://power.larc.nasa.gov/api/temporal/hourly/point

Project Repository: https://github.com/GhalaAl-malki/uqu-weather-project
