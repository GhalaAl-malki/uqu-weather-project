
# UQU Weather & Air Quality Dashboard

## Stage 5: Data Serving and Interactive Dashboard

### Project Overview

This dashboard provides an interactive environmental monitoring system for Umm Al-Qura University, Al-Abdiyah Campus, Makkah, Saudi Arabia.

It represents the serving stage of the data engineering lifecycle and visualizes processed environmental data stored in PostgreSQL.

## Dashboard Features

- Environmental overview with eight KPI cards.
- Weather monitoring: temperature, rainfall, wind speed, and visibility.
- Air quality monitoring: PM10 and PM2.5.
- Flood monitoring using river discharge data.
- Solar radiation and daily solar energy monitoring.
- Interactive charts and data tables.
- Date range filtering.
- Dataset selection through sidebar navigation.
- CSV data export.
- Automatic dashboard refresh every two minutes.
- Manual data refresh.
- Latest observation timestamps.
- Pipeline execution status and dataset monitoring.
- University-themed interface.

## Serving Architecture

Data Sources → ETL Pipeline → PostgreSQL → SQL Views → Streamlit Dashboard

The dashboard consumes processed data through the following PostgreSQL views:

- `v_hourly_environment`
- `v_air_quality_rolling`
- `v_daily_summary`
- `v_pipeline_status`

This approach separates data processing from visualization and avoids duplicating transformation logic in the dashboard.

## Technologies Used

- Python 3.13
- Streamlit
- Plotly
- Pandas
- SQLAlchemy
- PostgreSQL

## Installation and Setup

Run the following commands from the project root directory.

### 1. Create a virtual environment

```powershell
py -3.13 -m venv .venv
```

### 2. Install dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -r dashboard/requirements.txt
```

### 3. Configure the database

Create a local `.env` file using `.env.example` and configure the PostgreSQL connection.

Ensure that the database schema, pipeline migrations, and serving views are available.

Database credentials must not be committed to GitHub.

### 4. Run the dashboard

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

Open the following address in your browser:

http://localhost:8501

## Data Refresh Mechanism

The dashboard automatically checks the database every two minutes. Users can also refresh the displayed data manually.

Automatic data ingestion is managed separately by the Prefect pipeline scheduler, which must be running for scheduled ingestion.

## Data Quality and Limitations

- Missing measurements are handled without replacing them with artificial values.
- NASA POWER solar data may have a publication delay.
- Daily solar energy is displayed for complete daily measurements.
- Air quality rolling averages support environmental monitoring.
- River discharge represents modeled data rather than direct campus flood measurements.

## Testing and Validation

The following functional tests were performed during dashboard development:

1. Pipeline integration.
2. Newly ingested data visualization.
3. Automatic dashboard refresh.
4. Date range filtering.
5. Dataset navigation.
6. CSV data export.
7. Pipeline status monitoring.

The integration test successfully inserted 145 new weather, air quality, and flood records with zero rejected records.

The solar ingestion test inserted 1,368 valid records with zero rejected records.

## Data Sources

- Open-Meteo: https://open-meteo.com/
- NASA POWER: https://power.larc.nasa.gov/

Open-Meteo data attribution: CC BY 4.0.

## Project Information

- University: Umm Al-Qura University
- Course: Data Engineering
- Project: Weather and Air Quality at UQU
- Study Location: Al-Abdiyah Campus, Makkah
- Responsibility: Retaj Alhazmi — Data Serving and Interactive Dashboard
- Year: 2026

