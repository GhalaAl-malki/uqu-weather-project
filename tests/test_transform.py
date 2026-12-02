"""Unit tests for pipeline.transform, run against the real saved API samples."""
from __future__ import annotations

from datetime import date, datetime

import pandas as pd
import pytest

from pipeline.contracts import CONTRACTS
from pipeline.transform import SchemaError, transform


def db_columns(source: str) -> list[str]:
    return [c.name for c in CONTRACTS[source].columns]


# ---------------------------------------------------------------------------
# Happy path: real samples produce tables shaped like the database tables
# ---------------------------------------------------------------------------
def test_weather_matches_table_and_drops_future_hours(weather_payload, now_utc):
    result = transform("weather", weather_payload, 1, now_utc)
    df = result.valid
    assert list(df.columns) == db_columns("weather")
    assert result.rows_received == 72                     # 3 days x 24 hours
    # now = 14:33 Riyadh, so hours 15:00..23:00 of 2 Dec (9 hours) are forecasts
    assert result.rows_not_yet_available == 9
    assert len(df) == 63 and result.rejected.empty
    assert df["observed_at"].max() == pd.Timestamp("2026-12-02 14:00")
    assert df["observed_at"].dt.tz is None                # matches "timestamp without time zone"
    assert (df["location_id"] == 1).all()
    assert df["observed_at"].is_monotonic_increasing


def test_air_quality_keeps_real_dust_event(air_quality_payload, now_utc):
    result = transform("air_quality", air_quality_payload, 1, now_utc)
    assert list(result.valid.columns) == db_columns("air_quality")
    assert result.rejected.empty
    # A real dust episode must survive validation, not be treated as an error.
    assert result.valid["pm10"].max() > 300


def test_flood_is_daily_and_uses_dates(flood_payload, now_utc):
    result = transform("flood", flood_payload, 1, now_utc)
    df = result.valid
    assert list(df.columns) == db_columns("flood")
    assert len(df) == 8 and result.rows_not_yet_available == 0
    assert all(isinstance(d, date) and not isinstance(d, datetime) for d in df["observed_date"])


def test_solar_skips_unpublished_hours_and_is_utc(solar_payload, now_utc):
    result = transform("solar", solar_payload, 1, now_utc)
    df = result.valid
    assert list(df.columns) == db_columns("solar")
    assert result.rows_received == 3624
    assert result.rows_not_yet_available == 2232          # still -999 at NASA
    assert len(df) == 1392 and result.rejected.empty
    assert str(df["observed_at"].dt.tz) == "UTC"          # matches "timestamp with time zone"
    # Physical sanity check of the UTC fix: average radiation must peak at
    # 09:00 UTC = 12:00 in Riyadh (solar noon), and nights must be zero.
    by_hour = df.groupby(df["observed_at"].dt.hour)["solar_radiation"].mean()
    assert by_hour.idxmax() == 9
    assert by_hour.loc[[18, 19, 20, 21, 22, 23, 0, 1]].eq(0).all()


def test_transform_is_deterministic(weather_payload, now_utc):
    first = transform("weather", weather_payload, 1, now_utc).valid
    second = transform("weather", weather_payload, 1, now_utc).valid
    pd.testing.assert_frame_equal(first, second)


def test_source_coordinates_are_reported(weather_payload, now_utc):
    lat, lon = transform("weather", weather_payload, 1, now_utc).source_coordinates
    # The model grid cell is near, but not exactly at, the campus.
    assert abs(lat - 21.3316) < 0.1 and abs(lon - 39.9502) < 0.1


# ---------------------------------------------------------------------------
# Structural problems stop the batch (SchemaError)
# ---------------------------------------------------------------------------
def test_missing_block_raises(weather_payload, now_utc):
    del weather_payload["hourly"]
    with pytest.raises(SchemaError, match="hourly"):
        transform("weather", weather_payload, 1, now_utc)


def test_unit_change_raises(weather_payload, now_utc):
    weather_payload["hourly_units"]["temperature_2m"] = "°F"
    with pytest.raises(SchemaError, match="unit"):
        transform("weather", weather_payload, 1, now_utc)


def test_arrays_of_different_length_raise(air_quality_payload, now_utc):
    air_quality_payload["hourly"]["pm10"].pop()
    with pytest.raises(SchemaError, match="different lengths"):
        transform("air_quality", air_quality_payload, 1, now_utc)


def test_solar_in_local_solar_time_is_refused(solar_payload, now_utc):
    solar_payload["header"]["time_standard"] = "LST"
    with pytest.raises(SchemaError, match="time_standard"):
        transform("solar", solar_payload, 1, now_utc)


# ---------------------------------------------------------------------------
# Bad rows are rejected individually, good rows still load
# ---------------------------------------------------------------------------
def test_invalid_rows_are_quarantined_with_reasons(air_quality_payload, now_utc):
    hourly = air_quality_payload["hourly"]
    hourly["pm10"][0] = -5.0                  # negative concentration
    hourly["pm2_5"][1] = 999.0                # PM2.5 larger than PM10
    hourly["pm10"][2] = None                  # both values missing
    hourly["pm2_5"][2] = None

    result = transform("air_quality", air_quality_payload, 1, now_utc)
    reasons = list(result.rejected["reason"])
    assert len(reasons) == 3
    assert any("pm10 below 0" in r for r in reasons)
    assert any("pm2_5_le_pm10" in r for r in reasons)
    assert any("all measurements are missing" in r for r in reasons)
    # The rejected record keeps the original values and is JSON-ready.
    first = result.rejected.iloc[0]["record"]
    assert isinstance(first["observed_at"], str)
    # Every other row still loads.
    assert len(result.valid) + len(result.rejected) == 63


def test_partly_missing_row_is_kept(weather_payload, now_utc):
    weather_payload["hourly"]["visibility"][0] = None      # one value missing
    result = transform("weather", weather_payload, 1, now_utc)
    assert result.rejected.empty
    assert pd.isna(result.valid.loc[0, "visibility"])     # stored as NULL, not invented


def test_duplicate_timestamps_keep_latest(weather_payload, now_utc):
    hourly = weather_payload["hourly"]
    for col in hourly:                                     # repeat the first hour
        hourly[col].append(hourly[col][0])
    hourly["temperature_2m"][-1] = 25.55
    result = transform("weather", weather_payload, 1, now_utc)
    assert result.duplicates_removed == 1
    first_hour = result.valid.loc[result.valid["observed_at"] == pd.Timestamp("2026-11-30 00:00")]
    assert first_hour["temperature_2m"].item() == 25.55   # the later copy wins
