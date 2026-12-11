"""
Database connection helpers.

Run ``python -m pipeline.db`` to check that Python can reach the PostgreSQL
database and to print the current row count of every table.
"""
from __future__ import annotations

import logging

from sqlalchemy import URL, create_engine, text
from sqlalchemy.engine import Engine

from pipeline.config import Settings, load_settings

logger = logging.getLogger(__name__)

# The five tables designed by Amerah Hassanien, in foreign-key order.
PROJECT_TABLES = ("locations", "weather", "air_quality", "flood", "solar")


def get_engine(settings: Settings | None = None) -> Engine:
    """Create a SQLAlchemy engine for the project database.

    ``URL.create`` builds the connection string safely, so a password that
    contains special characters (such as @ or :) still works.
    ``pool_pre_ping`` tests a connection before using it, so a database restart
    between scheduled runs does not crash the pipeline.
    """
    settings = settings or load_settings()
    db = settings.database
    url = URL.create(
        drivername="postgresql+psycopg2",
        username=db.user,
        password=db.password,
        host=db.host,
        port=db.port,
        database=db.name,
    )
    return create_engine(url, pool_pre_ping=True)


def table_row_counts(engine: Engine) -> dict[str, int]:
    """Return {table_name: row_count} for every project table."""
    counts: dict[str, int] = {}
    with engine.connect() as conn:
        for table in PROJECT_TABLES:
            # Table names come from the fixed tuple above, never from user input.
            counts[table] = conn.execute(
                text(f"SELECT count(*) FROM public.{table}")
            ).scalar_one()
    return counts


def check_connection() -> None:
    """Connect, report the server version and the row count of each table."""
    settings = load_settings()
    engine = get_engine(settings)
    with engine.connect() as conn:
        version = conn.execute(text("SHOW server_version")).scalar_one()
    logger.info(
        "Connected to '%s' on %s:%s (PostgreSQL %s)",
        settings.database.name, settings.database.host, settings.database.port, version,
    )
    for table, count in table_row_counts(engine).items():
        logger.info("  %-12s %5d rows", table, count)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    check_connection()
