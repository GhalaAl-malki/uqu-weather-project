"""
Data contracts: the formal rules every row must satisfy before it is loaded.

A contract is written as data (a list of column rules), not as scattered
``if`` statements, so the rules are easy to read, review and cite in the report.
``pipeline.validate`` applies these contracts to each batch automatically.

Value ranges are physical-plausibility limits for the Makkah region with a
wide safety margin. They are meant to catch broken or corrupted values (for
example a unit change, a sign error or a sentinel such as -999), not to reject
genuine extreme weather. For instance, PM10 above 300 ug/m3 is real during dust
storms (347 ug/m3 was observed in the 2026-12-02 sample), so the PM10 limit is
set far higher.

Each column's dtype and numeric precision mirror Amerah Hassanien's table definition,
so a value that passes here also fits the database column.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import pandas as pd


@dataclass(frozen=True)
class ColumnRule:
    name: str
    nullable: bool = True
    min_value: float | None = None
    max_value: float | None = None
    decimals: int | None = None          # scale of the numeric(p, s) column


@dataclass(frozen=True)
class RowRule:
    """A rule that compares several columns of the same row."""
    name: str
    description: str
    check: Callable[[pd.DataFrame], pd.Series]   # True = row passes


@dataclass(frozen=True)
class Contract:
    table: str
    key: tuple[str, ...]                 # matches the UNIQUE constraint in the database
    columns: tuple[ColumnRule, ...]
    measurement_columns: tuple[str, ...]
    row_rules: tuple[RowRule, ...] = field(default_factory=tuple)
    expected_units: dict[str, str] = field(default_factory=dict)


def _le_or_null(smaller: str, larger: str) -> Callable[[pd.DataFrame], pd.Series]:
    """Row passes if smaller <= larger, or if either value is missing."""
    def check(df: pd.DataFrame) -> pd.Series:
        return df[smaller].isna() | df[larger].isna() | (df[smaller] <= df[larger])
    return check


WEATHER = Contract(
    table="weather",
    key=("location_id", "observed_at"),
    columns=(
        ColumnRule("location_id", nullable=False),
        ColumnRule("observed_at", nullable=False),
        ColumnRule("temperature_2m", min_value=-10, max_value=60, decimals=2),
        ColumnRule("rain", min_value=0, max_value=300, decimals=2),
        ColumnRule("precipitation", min_value=0, max_value=300, decimals=2),
        ColumnRule("wind_speed_10m", min_value=0, max_value=250, decimals=2),
        ColumnRule("visibility", min_value=0, max_value=100_000, decimals=2),
    ),
    measurement_columns=("temperature_2m", "rain", "precipitation", "wind_speed_10m", "visibility"),
    row_rules=(
        RowRule("rain_le_precipitation",
                "rain is one component of total precipitation, so rain <= precipitation",
                _le_or_null("rain", "precipitation")),
    ),
    expected_units={"temperature_2m": "°C", "rain": "mm", "precipitation": "mm",
                    "wind_speed_10m": "km/h", "visibility": "m"},
)

AIR_QUALITY = Contract(
    table="air_quality",
    key=("location_id", "observed_at"),
    columns=(
        ColumnRule("location_id", nullable=False),
        ColumnRule("observed_at", nullable=False),
        ColumnRule("pm10", min_value=0, max_value=10_000, decimals=2),
        ColumnRule("pm2_5", min_value=0, max_value=5_000, decimals=2),
    ),
    measurement_columns=("pm10", "pm2_5"),
    row_rules=(
        RowRule("pm2_5_le_pm10",
                "PM2.5 particles are a subset of PM10, so pm2_5 <= pm10",
                _le_or_null("pm2_5", "pm10")),
    ),
    expected_units={"pm10": "μg/m³", "pm2_5": "μg/m³"},
)

FLOOD = Contract(
    table="flood",
    key=("location_id", "observed_date"),
    columns=(
        ColumnRule("location_id", nullable=False),
        ColumnRule("observed_date", nullable=False),
        ColumnRule("river_discharge", min_value=0, max_value=100_000, decimals=4),
    ),
    measurement_columns=("river_discharge",),
    expected_units={"river_discharge": "m³/s"},
)

SOLAR = Contract(
    table="solar",
    key=("location_id", "observed_at"),
    columns=(
        ColumnRule("location_id", nullable=False),
        ColumnRule("observed_at", nullable=False),
        # Hourly energy on a horizontal surface cannot exceed the solar
        # constant (~1361 W/m2 for one hour); 1400 leaves a small margin.
        ColumnRule("solar_radiation", min_value=0, max_value=1_400, decimals=2),
    ),
    measurement_columns=("solar_radiation",),
    expected_units={"ALLSKY_SFC_SW_DWN": "Wh/m^2"},
)

CONTRACTS: dict[str, Contract] = {
    "weather": WEATHER,
    "air_quality": AIR_QUALITY,
    "flood": FLOOD,
    "solar": SOLAR,
}
