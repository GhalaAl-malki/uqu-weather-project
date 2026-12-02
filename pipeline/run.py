"""
Run the full ETL pipeline once: extract -> transform/validate -> load,
for every location in the locations table and every source.

    python -m pipeline.run                       # all four sources
    python -m pipeline.run --sources weather air_quality

Each (location, source) pair is independent: if one source is down, the
others still load, and the failure is recorded in pipeline_runs with its
error message. The command exits with code 1 if any source failed, so a
scheduler can detect the failure.

Step 6 wraps these same functions in a Prefect flow to add scheduling,
task dependencies and a run-history UI; this module is the plain-Python core.
"""
from __future__ import annotations

import argparse
import logging
import sys
from dataclasses import dataclass
from datetime import datetime, timezone

import requests

from pipeline.config import load_settings
from pipeline.contracts import CONTRACTS
from pipeline.db import get_engine
from pipeline.extract import SOURCES, Location, extract_source, load_locations
from pipeline.load import finish_run, save_rejected, start_run, upsert
from pipeline.transform import transform

logger = logging.getLogger(__name__)


@dataclass
class SourceOutcome:
    source: str
    location_id: int
    status: str
    message: str


def run_source(engine, settings, session, loc: Location, source: str) -> SourceOutcome:
    """Extract, transform and load one source for one location."""
    url, params = SOURCES[source](loc, settings, datetime.now(timezone.utc).date())
    source_url = requests.Request("GET", url, params=params).prepare().url

    # The run row is committed on its own first, so even a crash leaves a trace.
    with engine.begin() as conn:
        run_id = start_run(conn, source, loc.location_id, source_url)

    try:
        raw = extract_source(source, loc, settings, session=session)
        result = transform(source, raw.payload, loc.location_id)
        logger.info("%s: source grid point %s (campus %.4f, %.4f)",
                    source, result.source_coordinates, loc.latitude, loc.longitude)

        # Upsert, rejected rows and the final status commit together, or not at all.
        with engine.begin() as conn:
            counts = upsert(conn, result.valid, CONTRACTS[source])
            rejected = save_rejected(conn, run_id, source, result.rejected)
            status = "partial" if rejected else "success"
            finish_run(conn, run_id, status=status, rows_fetched=result.rows_received,
                       counts=counts, rows_rejected=rejected)

        message = (f"fetched {result.rows_received}, not yet available "
                   f"{result.rows_not_yet_available}, inserted {counts.inserted}, "
                   f"updated {counts.updated}, unchanged {counts.unchanged}, "
                   f"rejected {rejected}")
        logger.info("%s run %d %s: %s", source, run_id, status.upper(), message)
        return SourceOutcome(source, loc.location_id, status, message)

    except Exception as exc:  # record any failure, then let the other sources run
        logger.exception("%s run %d FAILED", source, run_id)
        with engine.begin() as conn:
            finish_run(conn, run_id, status="failed",
                       error_message=f"{type(exc).__name__}: {exc}")
        return SourceOutcome(source, loc.location_id, "failed", str(exc))


def run_pipeline(sources: list[str] | None = None) -> list[SourceOutcome]:
    settings = load_settings()
    engine = get_engine(settings)
    session = requests.Session()
    outcomes = []
    for loc in load_locations(engine):
        for source in sources or list(SOURCES):
            outcomes.append(run_source(engine, settings, session, loc, source))
    return outcomes


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the ETL pipeline once.")
    parser.add_argument("--sources", nargs="+", choices=list(SOURCES),
                        help="only run these sources (default: all)")
    args = parser.parse_args()

    settings = load_settings()
    logging.basicConfig(level=settings.log_level,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    outcomes = run_pipeline(args.sources)

    failed = [o for o in outcomes if o.status == "failed"]
    logger.info("Pipeline finished: %d ok, %d failed", len(outcomes) - len(failed), len(failed))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
