"""
Measure how far behind real time NASA POWER hourly solar data currently is.

NASA POWER marks hours it has not processed yet with the fill value -999.
This script requests the last N days (default 180) and reports the newest
hour that has a real value. The result tells us how long the pipeline's
solar look-back window must be, and it is evidence for the data provenance
section of the report.

Usage:
    python -m tools.check_nasa_latency
    python -m tools.check_nasa_latency --days 365
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone

import requests

URL = "https://power.larc.nasa.gov/api/temporal/hourly/point"
LAT, LON = 21.3316027, 39.9502219   # UQU Al-Abdiyah campus (same as locations table)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=180)
    args = parser.parse_args()

    today = datetime.now(timezone.utc).date()
    start = today - timedelta(days=args.days)
    params = {
        "parameters": "ALLSKY_SFC_SW_DWN", "community": "RE",
        "latitude": LAT, "longitude": LON,
        "start": start.strftime("%Y%m%d"), "end": today.strftime("%Y%m%d"),
        "format": "JSON", "time-standard": "UTC",
    }
    resp = requests.get(URL, params=params, timeout=120)
    resp.raise_for_status()
    body = resp.json()
    fill = body["header"]["fill_value"]
    values = body["properties"]["parameter"]["ALLSKY_SFC_SW_DWN"]

    valid = [k for k, v in values.items() if v != fill]
    print(f"Requested {start} to {today} (UTC): {len(values)} hours")
    print(f"Sources: {body['header'].get('sources')}")
    print(f"Hours with real values: {len(valid)}   fill ({fill}): {len(values) - len(valid)}")
    if valid:
        newest = datetime.strptime(valid[-1], "%Y%m%d%H").replace(tzinfo=timezone.utc)
        lag = datetime.now(timezone.utc) - newest
        print(f"Oldest real value: {valid[0]}   Newest real value: {valid[-1]} UTC")
        print(f"Current lag: {lag.days} days")
    else:
        print("No real values in this window; try a larger --days value.")


if __name__ == "__main__":
    main()
