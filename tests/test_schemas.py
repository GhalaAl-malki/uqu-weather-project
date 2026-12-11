"""Unit tests for the Pandera schemas in pipeline.schemas."""
from __future__ import annotations

import pandas as pd
import pytest

from pipeline.contracts import CONTRACTS
from pipeline.schemas import SCHEMAS, SchemaErrors
from pipeline.transform import transform
from pipeline.validate import ContractViolation, validate


def test_every_contract_has_a_matching_schema():
    assert set(SCHEMAS) == set(CONTRACTS)
    for source, contract in CONTRACTS.items():
        assert list(SCHEMAS[source].columns) == [c.name for c in contract.columns]


@pytest.mark.parametrize("source", ["weather", "air_quality", "flood", "solar"])
def test_real_samples_pass_their_schema(source, request, now_utc):
    payload = request.getfixturevalue(f"{source}_payload")
    result = transform(source, payload, 1, now_utc)
    assert len(result.valid) > 0
    SCHEMAS[source].validate(result.valid, lazy=True)     # raises if any rule is broken


def test_schema_catches_out_of_range_value(weather_payload, now_utc):
    df = transform("weather", weather_payload, 1, now_utc).valid
    df.loc[0, "temperature_2m"] = 75.0
    with pytest.raises(SchemaErrors) as err:
        SCHEMAS["weather"].validate(df, lazy=True)
    assert "temperature_2m" in set(err.value.failure_cases["column"].dropna())


def test_schema_catches_cross_column_rule(air_quality_payload, now_utc):
    df = transform("air_quality", air_quality_payload, 1, now_utc).valid
    df.loc[0, "pm2_5"] = df.loc[0, "pm10"] + 10
    with pytest.raises(SchemaErrors) as err:
        SCHEMAS["air_quality"].validate(df, lazy=True)
    assert "pm2_5_le_pm10" in set(err.value.failure_cases["check"].astype(str))


def test_schema_catches_duplicate_key(flood_payload, now_utc):
    df = transform("flood", flood_payload, 1, now_utc).valid
    duplicated = pd.concat([df, df.iloc[[0]]], ignore_index=True)
    with pytest.raises(SchemaErrors):
        SCHEMAS["flood"].validate(duplicated, lazy=True)


def test_validate_stops_if_a_loadable_row_breaks_the_schema(weather_payload, now_utc, monkeypatch):
    # Simulate a bug: a contract rule silently stops working. The Pandera gate
    # inside validate() must still stop the batch.
    import pipeline.validate as v
    df = transform("weather", weather_payload, 1, now_utc).valid
    df.loc[0, "temperature_2m"] = 75.0
    loose = CONTRACTS["weather"].__class__(
        table="weather", key=CONTRACTS["weather"].key,
        columns=tuple(c if c.name != "temperature_2m" else c.__class__("temperature_2m", decimals=2)
                      for c in CONTRACTS["weather"].columns),
        measurement_columns=CONTRACTS["weather"].measurement_columns,
        row_rules=CONTRACTS["weather"].row_rules,
        expected_units=CONTRACTS["weather"].expected_units,
    )
    with pytest.raises(ContractViolation):
        v.validate(df, loose)
