"""
Load stage: write a validated table into Amerah Hassanien's database table with an
idempotent upsert, and record what happened in pipeline_runs / rejected_records.

How the upsert works (ELT pattern: Python stages, SQL merges):

    1. Python copies the validated rows into a temporary *staging* table that
       has exactly the target table's columns and types. It disappears
       automatically when the transaction ends.
    2. One SQL statement merges staging into the real table:

           INSERT ... SELECT ... FROM staging
           ON CONFLICT (location_id, observed_at) DO UPDATE
               SET col = COALESCE(new.col, old.col), ...
               WHERE old values IS DISTINCT FROM new values
           RETURNING (xmax = 0) AS inserted

       * ON CONFLICT uses Amerah Hassanien's UNIQUE constraint, so a timestamp that
         already exists is updated instead of duplicated. Re-running the same
         data therefore changes nothing (idempotent).
       * COALESCE means a later NULL never erases a value we already have.
       * The WHERE clause skips rows whose values did not change, so
         "unchanged" rows are not rewritten and can be counted separately.
       * (xmax = 0) is true for rows that were newly inserted and false for
         rows that were updated, which gives exact inserted/updated counts.

Everything for one dataset (upsert + rejected rows + run status) happens in a
single transaction: the database never contains half of a batch.
"""
from __future__ import annotations

import json
import logging
import math
from dataclasses import dataclass
from datetime import date, datetime

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Connection

from pipeline.contracts import Contract

logger = logging.getLogger(__name__)


@dataclass
class LoadCounts:
    staged: int
    inserted: int
    updated: int

    @property
    def unchanged(self) -> int:
        return self.staged - self.inserted - self.updated


# ----------------------------------------------------------------------------
# Value conversion: pandas/numpy values -> plain Python values for the driver
# ----------------------------------------------------------------------------
def _to_db_value(value):
    """Convert one cell so psycopg2 stores it correctly.

    * NaN/NaT/None -> None (SQL NULL). A float NaN must not reach the database:
      PostgreSQL's numeric type would store it as the special value 'NaN'.
    * pandas Timestamp -> datetime (keeps tzinfo for timestamptz columns).
    * numpy scalars -> plain int/float (psycopg2 cannot adapt numpy.int64).
    """
    if value is None:
        return None
    if isinstance(value, pd.Timestamp):
        return None if pd.isna(value) else value.to_pydatetime()
    if isinstance(value, (datetime, date)):
        return value
    if isinstance(value, float) and math.isnan(value):
        return None
    if hasattr(value, "item"):
        value = value.item()
        if isinstance(value, float) and math.isnan(value):
            return None
    return value


def dataframe_to_records(df: pd.DataFrame) -> list[dict]:
    return [
        {col: _to_db_value(val) for col, val in row.items()}
        for row in df.to_dict(orient="records")
    ]


# ----------------------------------------------------------------------------
# SQL builders (pure functions: easy to read, print and unit-test)
# ----------------------------------------------------------------------------
def staging_table_sql(contract: Contract) -> tuple[str, str]:
    """Return (staging table name, CREATE statement)."""
    cols = ", ".join(c.name for c in contract.columns)
    name = f"stg_{contract.table}"
    # WITH NO DATA copies the column names and types but no rows and no
    # constraints. ON COMMIT DROP removes the table when the transaction ends.
    sql = (
        f"CREATE TEMP TABLE {name} ON COMMIT DROP AS "
        f"SELECT {cols} FROM public.{contract.table} WITH NO DATA"
    )
    return name, sql


def staging_insert_sql(contract: Contract, staging: str) -> str:
    cols = [c.name for c in contract.columns]
    return (
        f"INSERT INTO {staging} ({', '.join(cols)}) "
        f"VALUES ({', '.join(':' + c for c in cols)})"
    )


def merge_sql(contract: Contract, staging: str) -> str:
    cols = [c.name for c in contract.columns]
    key = list(contract.key)
    values = [c for c in cols if c not in key]
    kept = [f"COALESCE(EXCLUDED.{c}, t.{c})" for c in values]
    return f"""
WITH merged AS (
    INSERT INTO public.{contract.table} AS t ({', '.join(cols)})
    SELECT {', '.join(cols)} FROM {staging}
    ON CONFLICT ({', '.join(key)}) DO UPDATE SET
        {', '.join(f'{c} = {k}' for c, k in zip(values, kept))}
    WHERE ({', '.join(f't.{c}' for c in values)})
          IS DISTINCT FROM ({', '.join(kept)})
    RETURNING (xmax = 0) AS inserted
)
SELECT count(*) FILTER (WHERE inserted)     AS inserted,
       count(*) FILTER (WHERE NOT inserted) AS updated
FROM merged
""".strip()


# ----------------------------------------------------------------------------
# Database operations
# ----------------------------------------------------------------------------
def upsert(conn: Connection, df: pd.DataFrame, contract: Contract) -> LoadCounts:
    """Stage the rows and merge them into the target table."""
    if df.empty:
        return LoadCounts(staged=0, inserted=0, updated=0)
    staging, create_sql = staging_table_sql(contract)
    conn.execute(text(create_sql))
    conn.execute(text(staging_insert_sql(contract, staging)), dataframe_to_records(df))
    row = conn.execute(text(merge_sql(contract, staging))).one()
    return LoadCounts(staged=len(df), inserted=int(row.inserted), updated=int(row.updated))


def start_run(conn: Connection, dataset: str, location_id: int, source_url: str) -> int:
    return conn.execute(
        text(
            "INSERT INTO public.pipeline_runs (dataset, location_id, source_url) "
            "VALUES (:dataset, :location_id, :source_url) RETURNING run_id"
        ),
        {"dataset": dataset, "location_id": location_id, "source_url": source_url},
    ).scalar_one()


def finish_run(
    conn: Connection,
    run_id: int,
    *,
    status: str,
    rows_fetched: int | None = None,
    counts: LoadCounts | None = None,
    rows_rejected: int | None = None,
    error_message: str | None = None,
) -> None:
    conn.execute(
        text(
            """
            UPDATE public.pipeline_runs
               SET finished_at    = now(),
                   status         = :status,
                   rows_fetched   = :rows_fetched,
                   rows_inserted  = :rows_inserted,
                   rows_updated   = :rows_updated,
                   rows_unchanged = :rows_unchanged,
                   rows_rejected  = :rows_rejected,
                   error_message  = :error_message
             WHERE run_id = :run_id
            """
        ),
        {
            "run_id": run_id,
            "status": status,
            "rows_fetched": rows_fetched,
            "rows_inserted": counts.inserted if counts else None,
            "rows_updated": counts.updated if counts else None,
            "rows_unchanged": counts.unchanged if counts else None,
            "rows_rejected": rows_rejected,
            "error_message": error_message[:2000] if error_message else None,
        },
    )


def save_rejected(conn: Connection, run_id: int, dataset: str, rejected: pd.DataFrame) -> int:
    if rejected.empty:
        return 0
    conn.execute(
        text(
            "INSERT INTO public.rejected_records (run_id, dataset, record, reason) "
            "VALUES (:run_id, :dataset, CAST(:record AS jsonb), :reason)"
        ),
        [
            {
                "run_id": run_id,
                "dataset": dataset,
                "record": json.dumps(row["record"], ensure_ascii=False),
                "reason": row["reason"],
            }
            for _, row in rejected.iterrows()
        ],
    )
    return len(rejected)
