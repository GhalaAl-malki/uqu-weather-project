"""
Validation: apply a Contract (pipeline.contracts) to a transformed table and
split it into rows that may be loaded and rows that must be rejected.

Two kinds of failure are handled differently, on purpose:

* Programming errors in our own transform (a missing column, a wrong dtype, a
  duplicated key) raise ContractViolation immediately. They mean the code is
  wrong, and loading anything would be unsafe.
* Problems in the *data* (a value out of range, a broken cross-column rule, a
  row with no measurements at all) reject only the affected rows. Each
  rejected row keeps its original values and the name of every rule it broke,
  so it can be stored in rejected_records and explained later.

Finally, the rows that will be loaded are checked against the Pandera schema
of their table (pipeline.schemas), built from the same contract. This is a
formal gate: if any of them breaks a schema rule, the batch stops.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
import math

import pandas as pd

from pipeline.contracts import Contract
from pipeline.schemas import SchemaErrors, schema_for


class ContractViolation(ValueError):
    """The transformed table itself does not match its contract."""


@dataclass
class ValidationResult:
    valid: pd.DataFrame
    rejected: pd.DataFrame      # columns: record (JSON-ready dict), reason (str)


def _json_ready(value):
    """Convert one cell to something json.dumps can store in a jsonb column."""
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    if isinstance(value, (pd.Timestamp, datetime, date)):
        return value.isoformat()
    if hasattr(value, "item"):            # numpy scalar -> Python scalar
        return value.item()
    return value


def validate(df: pd.DataFrame, contract: Contract) -> ValidationResult:
    expected = [c.name for c in contract.columns]

    # ---- structural checks: these indicate a bug, so stop -------------------
    if list(df.columns) != expected:
        raise ContractViolation(f"{contract.table}: columns {list(df.columns)} != {expected}")
    if df.duplicated(subset=list(contract.key)).any():
        raise ContractViolation(f"{contract.table}: duplicate keys reached validation")
    for col in contract.measurement_columns:
        if not pd.api.types.is_float_dtype(df[col]):
            raise ContractViolation(f"{contract.table}.{col} has dtype {df[col].dtype}, expected float")

    # ---- row-level checks: collect every reason per row ----------------------
    reasons = pd.Series([[] for _ in range(len(df))], index=df.index, dtype=object)

    def flag(mask: pd.Series, reason: str) -> None:
        for idx in mask[mask].index:
            reasons.at[idx].append(reason)

    for rule in contract.columns:
        series = df[rule.name]
        if not rule.nullable:
            flag(series.isna(), f"{rule.name} is missing")
        if rule.min_value is not None:
            flag(series.notna() & (series < rule.min_value),
                 f"{rule.name} below {rule.min_value}")
        if rule.max_value is not None:
            flag(series.notna() & (series > rule.max_value),
                 f"{rule.name} above {rule.max_value}")

    no_data = df[list(contract.measurement_columns)].isna().all(axis=1)
    flag(no_data, "all measurements are missing")

    for rule in contract.row_rules:
        flag(~rule.check(df).fillna(False).astype(bool), rule.name)

    bad = reasons.map(bool)
    valid = df.loc[~bad].copy()

    # Round to the scale of each numeric(p, s) column so values match what
    # PostgreSQL will store (this also makes "unchanged" comparisons reliable).
    for rule in contract.columns:
        if rule.decimals is not None:
            valid[rule.name] = valid[rule.name].round(rule.decimals)

    # ---- formal gate: the rows to be loaded must satisfy the Pandera schema --
    valid = valid.reset_index(drop=True)
    try:
        schema_for(contract).validate(valid, lazy=True)
    except SchemaErrors as exc:
        cases = exc.failure_cases[["column", "check", "failure_case"]].head(5).to_dict("records")
        raise ContractViolation(
            f"{contract.table}: rows about to be loaded broke the Pandera schema: {cases}"
        ) from exc

    rejected_rows = df.loc[bad]
    rejected = pd.DataFrame(
        {
            "record": [
                {k: _json_ready(v) for k, v in row.items()}
                for row in rejected_rows.to_dict(orient="records")
            ],
            "reason": ["; ".join(reasons.at[i]) for i in rejected_rows.index],
        }
    )
    return ValidationResult(valid=valid, rejected=rejected)
