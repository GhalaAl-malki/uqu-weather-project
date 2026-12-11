"""
Transform stage: turn each raw API response into a clean table whose columns
match Amerah Hassanien's database table exactly.

For every source this module:
    1. checks the response structure (the "shape contract"): required keys are
       present, all arrays have the same length, and the units are the ones we
       expect. A structural problem stops the batch with SchemaError, because
       it means the source changed and silently guessing would be unsafe;
    2. flattens the nested JSON into one row per timestamp;
    3. parses timestamps into the exact type of the target column;
    4. converts the source's missing-value markers to NULL;
    5. drops rows that are not real observations yet (future forecast hours,
       NASA hours still marked -999);
    6. removes duplicate timestamps;
    7. hands the table to pipeline.validate, which splits it into valid rows
       and rejected rows using the contracts in pipeline.contracts.

Nothing here touches the database, so it can be unit-tested with the saved
API samples in tests/fixtures and no internet or PostgreSQL connection.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import pandas as pd

from pipeline.contracts import CONTRACTS, Contract
from pipeline.validate import ValidationResult, validate

logger = logging.getLogger(__name__)


class SchemaError(ValueError):
    """The raw response does not have the structure the pipeline relies on."""


@dataclass
class TransformResult:
    source: str
    valid: pd.DataFrame                  # rows ready to load, columns = DB columns
    rejected: pd.DataFrame               # columns: record (dict), reason (str)
    rows_received: int                   # timestamps in the raw response
    rows_not_yet_available: int          # future hours or NASA fill values (not errors)
    duplicates_removed: int
    source_coordinates: tuple[float, float] | None


# ----------------------------------------------------------------------------
# Shape checks
# ----------------------------------------------------------------------------
def _require(payload: dict, *path: str) -> Any:
    node: Any = payload
    for key in path:
        if not isinstance(node, dict) or key not in node:
            raise SchemaError(f"response is missing '{'.'.join(path)}'")
        node = node[key]
    return node


def _check_units(actual: dict[str, str], contract: Contract) -> None:
    for column, unit in contract.expected_units.items():
        if actual.get(column) != unit:
            raise SchemaError(
                f"{contract.table}: unit of '{column}' is {actual.get(column)!r}, "
                f"expected {unit!r}; the source changed and values would be wrong"
            )


def _block_to_frame(block: dict[str, list], columns: list[str], table: str) -> pd.DataFrame:
    """Flatten Open-Meteo's column arrays {'time': [...], 'x': [...]} into rows."""
    missing = [c for c in ["time", *columns] if c not in block]
    if missing:
        raise SchemaError(f"{table}: response is missing columns {missing}")
    lengths = {c: len(block[c]) for c in ["time", *columns]}
    if len(set(lengths.values())) != 1:
        raise SchemaError(f"{table}: arrays have different lengths {lengths}")
    frame = pd.DataFrame({c: block[c] for c in ["time", *columns]})
    for c in columns:
        # None from JSON becomes NaN; anything non-numeric would raise here.
        frame[c] = pd.to_numeric(frame[c], errors="raise").astype("float64")
    return frame


# ----------------------------------------------------------------------------
# Shared cleaning steps
# ----------------------------------------------------------------------------
def _drop_duplicates(df: pd.DataFrame, contract: Contract) -> tuple[pd.DataFrame, int]:
    before = len(df)
    # keep="last": if a source repeats a timestamp, the later value is the newer one
    df = df.drop_duplicates(subset=list(contract.key), keep="last")
    return df, before - len(df)


def _finish(
    source: str,
    df: pd.DataFrame,
    received: int,
    not_yet: int,
    coords: tuple[float, float] | None,
) -> TransformResult:
    contract = CONTRACTS[source]
    df, dupes = _drop_duplicates(df, contract)
    ordered = [c.name for c in contract.columns]
    df = df[ordered].sort_values(list(contract.key)).reset_index(drop=True)
    checked: ValidationResult = validate(df, contract)
    logger.info(
        "%s: %d received, %d not yet available, %d duplicates, %d valid, %d rejected",
        source, received, not_yet, dupes, len(checked.valid), len(checked.rejected),
    )
    return TransformResult(
        source=source,
        valid=checked.valid,
        rejected=checked.rejected,
        rows_received=received,
        rows_not_yet_available=not_yet,
        duplicates_removed=dupes,
        source_coordinates=coords,
    )


def _local_now(payload: dict, now_utc: datetime) -> datetime:
    """Current wall-clock time in the response's own time zone (naive)."""
    offset = int(_require(payload, "utc_offset_seconds"))
    return (now_utc + timedelta(seconds=offset)).replace(tzinfo=None)


# ----------------------------------------------------------------------------
# One function per source
# ----------------------------------------------------------------------------
def _open_meteo_hourly(
    source: str, payload: dict, location_id: int, now_utc: datetime
) -> TransformResult:
    contract = CONTRACTS[source]
    _check_units(_require(payload, "hourly_units"), contract)
    frame = _block_to_frame(
        _require(payload, "hourly"), list(contract.measurement_columns), source
    )
    received = len(frame)

    # Open-Meteo sends local times such as "2026-12-02T14:00" (timezone=Asia/Riyadh).
    # The target columns are "timestamp without time zone", holding local time,
    # which is exactly how Amerah Hassanien stored the existing rows.
    frame["observed_at"] = pd.to_datetime(frame.pop("time"), format="%Y-%m-%dT%H:%M")

    # Hours after "now" are forecasts, not observations: keep them out.
    now_local = _local_now(payload, now_utc)
    is_future = frame["observed_at"] > now_local
    frame = frame.loc[~is_future].copy()

    frame["location_id"] = location_id
    coords = (float(payload["latitude"]), float(payload["longitude"]))
    return _finish(source, frame, received, int(is_future.sum()), coords)


def transform_weather(payload: dict, location_id: int, now_utc: datetime) -> TransformResult:
    return _open_meteo_hourly("weather", payload, location_id, now_utc)


def transform_air_quality(payload: dict, location_id: int, now_utc: datetime) -> TransformResult:
    return _open_meteo_hourly("air_quality", payload, location_id, now_utc)


def transform_flood(payload: dict, location_id: int, now_utc: datetime) -> TransformResult:
    contract = CONTRACTS["flood"]
    _check_units(_require(payload, "daily_units"), contract)
    frame = _block_to_frame(_require(payload, "daily"), ["river_discharge"], "flood")
    received = len(frame)

    # Daily values are dated in the response's time zone (GMT for this API).
    frame["observed_date"] = pd.to_datetime(frame.pop("time"), format="%Y-%m-%d").dt.date
    today = _local_now(payload, now_utc).date()
    is_future = frame["observed_date"] > today
    frame = frame.loc[~is_future].copy()

    frame["location_id"] = location_id
    coords = (float(payload["latitude"]), float(payload["longitude"]))
    return _finish("flood", frame, received, int(is_future.sum()), coords)


def transform_solar(payload: dict, location_id: int, now_utc: datetime) -> TransformResult:
    contract = CONTRACTS["solar"]
    header = _require(payload, "header")
    if header.get("time_standard") != "UTC":
        raise SchemaError(
            f"solar: time_standard is {header.get('time_standard')!r}, expected 'UTC'"
        )
    units = {name: meta.get("units") for name, meta in _require(payload, "parameters").items()}
    _check_units(units, contract)

    fill_value = float(_require(payload, "header", "fill_value"))
    series = _require(payload, "properties", "parameter", "ALLSKY_SFC_SW_DWN")
    if not isinstance(series, dict):
        raise SchemaError("solar: ALLSKY_SFC_SW_DWN is not a {timestamp: value} mapping")

    # NASA nests the values as {"YYYYMMDDHH": value}; flatten to rows.
    frame = pd.DataFrame(list(series.items()), columns=["time", "solar_radiation"])
    received = len(frame)
    frame["solar_radiation"] = pd.to_numeric(frame["solar_radiation"], errors="raise").astype("float64")

    # Hours NASA has not processed yet carry the fill value. They are not
    # errors and not zero: they simply do not exist yet, so they are skipped
    # rather than stored as empty placeholder rows. A later run will fetch
    # them once NASA publishes them.
    not_ready = frame["solar_radiation"] == fill_value
    frame = frame.loc[~not_ready].copy()

    # The target column is "timestamp with time zone": keep it timezone-aware.
    frame["observed_at"] = pd.to_datetime(frame.pop("time"), format="%Y%m%d%H", utc=True)
    frame = frame.loc[frame["observed_at"] <= now_utc].copy()

    frame["location_id"] = location_id
    coords_raw = _require(payload, "geometry", "coordinates")
    coords = (float(coords_raw[1]), float(coords_raw[0]))   # GeoJSON is [lon, lat]
    return _finish("solar", frame, received, int(not_ready.sum()), coords)


TRANSFORMERS = {
    "weather": transform_weather,
    "air_quality": transform_air_quality,
    "flood": transform_flood,
    "solar": transform_solar,
}


def transform(source: str, payload: dict, location_id: int,
              now_utc: datetime | None = None) -> TransformResult:
    """Entry point used by the pipeline: dispatch to the right source function."""
    now_utc = now_utc or datetime.now(timezone.utc)
    return TRANSFORMERS[source](payload, location_id, now_utc)
