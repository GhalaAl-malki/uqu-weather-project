"""
Apply the SQL migration files in ``sql/migrations`` to the project database.

Usage:
    python -m pipeline.migrate

Each ``.sql`` file is run in file-name order (001_..., 002_..., ...) inside
one transaction, so a file either applies completely or not at all. The
migration files are written to be idempotent (``IF NOT EXISTS``), which means
running this command again is always safe.
"""
from __future__ import annotations

import logging
from pathlib import Path

from sqlalchemy import text

from pipeline.config import PROJECT_ROOT
from pipeline.db import get_engine

logger = logging.getLogger(__name__)

MIGRATIONS_DIR = PROJECT_ROOT / "sql" / "migrations"

# Tables and views the migrations are expected to create (used for the final check).
# information_schema.tables lists views as well as tables.
EXPECTED_TABLES = (
    "pipeline_runs", "rejected_records",
    "v_hourly_environment", "v_air_quality_rolling", "v_daily_summary", "v_pipeline_status",
)


def migration_files(directory: Path = MIGRATIONS_DIR) -> list[Path]:
    """Return the migration files sorted by name."""
    files = sorted(directory.glob("*.sql"))
    if not files:
        raise FileNotFoundError(f"No .sql files found in {directory}")
    return files


def apply_migrations() -> None:
    engine = get_engine()
    for path in migration_files():
        sql = path.read_text(encoding="utf-8")
        # engine.begin() opens a transaction and commits it at the end of the
        # block, or rolls everything back if any statement fails.
        # The file is sent through a plain driver cursor with NO parameters:
        # with parameters, psycopg2 treats every "%" in the text (even inside a
        # SQL comment) as a placeholder and fails. Migration files are trusted
        # project files, so no parameter substitution is needed.
        with engine.begin() as conn:
            cursor = conn.connection.driver_connection.cursor()
            try:
                cursor.execute(sql)
            finally:
                cursor.close()
        logger.info("Applied %s", path.name)

    with engine.connect() as conn:
        existing = set(
            conn.execute(
                text(
                    "SELECT table_name FROM information_schema.tables "
                    "WHERE table_schema = 'public'"
                )
            ).scalars()
        )
    missing = [t for t in EXPECTED_TABLES if t not in existing]
    if missing:
        raise RuntimeError(f"Migration finished but tables are missing: {missing}")
    logger.info("Verified %d tables/views exist: %s", len(EXPECTED_TABLES), ", ".join(EXPECTED_TABLES))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    apply_migrations()
