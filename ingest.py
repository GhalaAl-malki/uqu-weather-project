from datetime import datetime, timedelta, timezone
from pathlib import Path
import time
import numpy as np
import pandas as pd
import requests

LAT = 21.3316027
LON = 39.9502219
TIMEZONE = "Asia/Riyadh"
OUT_DIR = Path("data")


def fetch_json(url: str, params: dict, retries: int = 3) -> dict:
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(url, params=params, timeout=30)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as exc:
            if attempt == retries:
                raise RuntimeError(f"Failed fetching {url}: {exc}") from exc
            time.sleep(2 * attempt)
    return {}


def get_weather() -> pd.DataFrame:
    data = fetch_json(
        "https://api.open-meteo.com/v1/forecast",
        {
            "latitude": LAT,
            "longitude": LON,
            "hourly": [
                "temperature_2m",
                "rain",
                "precipitation",
                "wind_speed_10m",
                "visibility",
            ],
            "timezone": TIMEZONE,
            "past_days": 2,
            "forecast_days": 2,
        },
    )
    df = pd.DataFrame(data["hourly"])
    df["observed_at"] = pd.to_datetime(df["time"])
    df = df.drop(columns=["time"]).drop_duplicates(subset=["observed_at"])
    for col in ["rain", "precipitation", "wind_speed_10m", "visibility"]:
        df.loc[df[col] < 0, col] = np.nan
    return df.sort_values("observed_at").reset_index(drop=True)


def get_air_quality() -> pd.DataFrame:
    data = fetch_json(
        "https://air-quality-api.open-meteo.com/v1/air-quality",
        {
            "latitude": LAT,
            "longitude": LON,
            "hourly": ["pm10", "pm2_5"],
            "timezone": TIMEZONE,
            "past_days": 2,
            "forecast_days": 2,
        },
    )
    df = pd.DataFrame(data["hourly"])
    df["observed_at"] = pd.to_datetime(df["time"])
    df = df.drop(columns=["time"]).drop_duplicates(subset=["observed_at"])
    for col in ["pm10", "pm2_5"]:
        df.loc[df[col] < 0, col] = np.nan
    return df.sort_values("observed_at").reset_index(drop=True)


def get_flood() -> pd.DataFrame:
    data = fetch_json(
        "https://flood-api.open-meteo.com/v1/flood",
        {
            "latitude": LAT,
            "longitude": LON,
            "daily": ["river_discharge"],
            "past_days": 3,
            "forecast_days": 3,
        },
    )
    df = pd.DataFrame(data["daily"])
    df["observed_date"] = pd.to_datetime(df["time"]).dt.date
    df = df.drop(columns=["time"]).drop_duplicates(subset=["observed_date"])
    df.loc[df["river_discharge"] < 0, "river_discharge"] = np.nan
    return df.sort_values("observed_date").reset_index(drop=True)


def get_solar(start_date: str, end_date: str) -> pd.DataFrame:
    data = fetch_json(
        "https://power.larc.nasa.gov/api/temporal/hourly/point",
        {
            "parameters": "ALLSKY_SFC_SW_DWN",
            "community": "re",
            "longitude": LON,
            "latitude": LAT,
            "start": start_date,
            "end": end_date,
            "format": "JSON",
        },
    )
    solar_dict = data["properties"]["parameter"]["ALLSKY_SFC_SW_DWN"]
    df = pd.DataFrame(
        list(solar_dict.items()), columns=["timestamp_utc", "solar_radiation"]
    )
    df["timestamp_utc"] = pd.to_datetime(
        df["timestamp_utc"], format="%Y%m%d%H", utc=True
    )
    df["observed_at"] = df["timestamp_utc"].dt.tz_convert(TIMEZONE)
    df.loc[
        (df["solar_radiation"] == -999.0) | (df["solar_radiation"] < 0),
        "solar_radiation",
    ] = np.nan
    df = df[["observed_at", "solar_radiation"]].drop_duplicates(
        subset=["observed_at"]
    )
    return df.sort_values("observed_at").reset_index(drop=True)


def run() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    end_dt = datetime.now(timezone.utc).date() - timedelta(days=7)
    start_dt = end_dt - timedelta(days=3)

    datasets = {
        "weather": get_weather(),
        "air_quality": get_air_quality(),
        "flood": get_flood(),
        "solar": get_solar(
            start_dt.strftime("%Y%m%d"), end_dt.strftime("%Y%m%d")
        ),
    }

    for name, df in datasets.items():
        out_path = OUT_DIR / f"{name}.csv"
        df.to_csv(out_path, index=False)
        print(f"[OK] {name}: {len(df)} rows -> {out_path}")


if __name__ == "__main__":
    run()