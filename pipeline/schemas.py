"""
Pandera validation schemas, generated from the data contracts.

The rules live in one place, ``pipeline.contracts``; this module turns each
contract into a ``pandera.DataFrameSchema`` so the same rules are enforced as
a formal, declarative schema:

* every column the database table expects, in order, and no other column;
* value ranges (``Check.in_range``) and NOT NULL rules for each column;
* the natural key (location + time) must be unique;
* cross-column rules, such as rain <= precipitation and PM2.5 <= PM10;
* every row must carry at least one measurement.

``pipeline.validate`` uses the contracts to split a batch into loadable and
rejected rows (with a reason per row), and then checks the loadable rows
against these schemas. If any row that is about to be loaded breaks a schema
rule, the batch stops: nothing invalid can reach the database silently.
"""
from __future__ import annotations

try:                                    # pandera >= 0.24
    import pandera.pandas as pa
except ImportError:                     # older pandera
    import pandera as pa

from pipeline.contracts import CONTRACTS, Contract


def _range_check(rule) -> list:
    if rule.min_value is not None and rule.max_value is not None:
        return [pa.Check.in_range(rule.min_value, rule.max_value)]
    if rule.min_value is not None:
        return [pa.Check.ge(rule.min_value)]
    if rule.max_value is not None:
        return [pa.Check.le(rule.max_value)]
    return []


def build_schema(contract: Contract) -> pa.DataFrameSchema:
    """Translate one data contract into a Pandera DataFrameSchema."""
    columns = {}
    for rule in contract.columns:
        if rule.name in contract.measurement_columns:
            dtype = "float64"            # numeric(p, s) columns arrive as floats
        elif rule.name == "location_id":
            dtype = "int64"              # foreign key to locations
        else:
            dtype = None                 # observed_at / observed_date: checked by transform
        columns[rule.name] = pa.Column(
            dtype, checks=_range_check(rule), nullable=rule.nullable, required=True
        )

    measurements = list(contract.measurement_columns)
    row_checks = [
        pa.Check(lambda df, cols=measurements: df[cols].notna().any(axis=1),
                 name="at_least_one_measurement"),
    ]
    for rule in contract.row_rules:
        row_checks.append(
            pa.Check(lambda df, r=rule: r.check(df).fillna(False).astype(bool),
                     name=rule.name)
        )

    return pa.DataFrameSchema(
        columns,
        checks=row_checks,
        unique=list(contract.key),
        strict=True,
        ordered=True,
        name=contract.table,
    )


SCHEMAS: dict[str, pa.DataFrameSchema] = {
    source: build_schema(contract) for source, contract in CONTRACTS.items()
}


def schema_for(contract: Contract) -> pa.DataFrameSchema:
    """The Pandera schema of the table a contract describes."""
    return SCHEMAS[contract.table]


SchemaErrors = pa.errors.SchemaErrors


if __name__ == "__main__":             # python -m pipeline.schemas : print the schemas
    for name, schema in SCHEMAS.items():
        print(f"\n=== {name} ===")
        print(schema)
