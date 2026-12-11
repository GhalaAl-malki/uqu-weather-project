"""
Orchestration with Prefect: scheduling, task dependencies, retries and a
run-history UI around the plain-Python pipeline in pipeline.run.

Flow "uqu-etl" (one run):

    ensure_schema  ->  get_locations  ->  process_source x N   (one task per source)
     (migrations)      (locations table)   extract -> transform -> load

    * ensure_schema must succeed before anything else runs (task dependency).
    * process_source tasks run in parallel; each one is independent, so a
      failing source does not stop the others.
    * Two layers of retry:
        - inside extract, fast HTTP retries (up to 3 attempts, 1 s then 2 s apart) for brief glitches;
        - here, Prefect re-runs a failed source task up to 2 more times,
          60 s apart, for longer outages. Every attempt is recorded in
          pipeline_runs, so the history shows failures and recoveries.
    * If any source still fails after its retries, the flow run ends as
      Failed, which is visible in the Prefect UI.

Schedules (two deployments of the same flow, served by one process):

    hourly-weather-air-quality   minute 5 of every hour      weather, air_quality
    daily-flood-solar            03:30 UTC (06:30 Riyadh)    flood, solar

    Open-Meteo updates weather and air quality hourly; running at minute 5
    gives the new hour time to appear. Flood data is daily and NASA solar data
    arrives in monthly batches about three months late, so polling those more
    than once a day would only repeat identical requests. This keeps us far
    below the APIs' fair-use limits (about 2 x 24 + 2 = 50 requests per day).

Usage:
    python -m pipeline.flows run                          # one run now, all sources
    python -m pipeline.flows run --sources weather solar  # one run, chosen sources
    python -m pipeline.flows serve                        # start the schedules
"""
from __future__ import annotations

import os

# Show the pipeline's own log messages (pipeline.extract, pipeline.load, ...)
# in the Prefect UI next to Prefect's messages. Must be set before importing prefect.
os.environ.setdefault("PREFECT_LOGGING_EXTRA_LOGGERS", "pipeline")

import argparse

import requests
from prefect import allow_failure, flow, serve, task
from prefect.cache_policies import NO_CACHE

from pipeline.config import load_settings
from pipeline.db import get_engine
from pipeline.extract import SOURCES, Location, load_locations
from pipeline.migrate import apply_migrations
from pipeline.run import run_source

HOURLY_SOURCES = ["weather", "air_quality"]
DAILY_SOURCES = ["flood", "solar"]


# Caching is switched off for every task: an ETL task must really run each
# time, because the whole point is to fetch data that may have changed.

@task(cache_policy=NO_CACHE)
def ensure_schema() -> None:
    """Apply the idempotent migrations so the tracking tables always exist."""
    apply_migrations()


@task(cache_policy=NO_CACHE)
def get_locations() -> list[Location]:
    engine = get_engine()
    try:
        return load_locations(engine)
    finally:
        engine.dispose()


@task(retries=2, retry_delay_seconds=60, cache_policy=NO_CACHE,
      task_run_name="{source}-location-{location.location_id}")
def process_source(source: str, location: Location) -> str:
    """Extract, transform and load one source; raise if it failed so Prefect retries."""
    settings = load_settings()
    engine = get_engine(settings)
    try:
        outcome = run_source(engine, settings, requests.Session(), location, source)
    finally:
        engine.dispose()
    if outcome.status == "failed":
        raise RuntimeError(f"{source} failed: {outcome.message}")
    return f"{source}: {outcome.status} ({outcome.message})"


@flow(name="uqu-etl")
def etl_flow(sources: list[str] | None = None) -> list[str]:
    sources = sources or list(SOURCES)
    unknown = set(sources) - set(SOURCES)
    if unknown:
        raise ValueError(f"Unknown sources: {sorted(unknown)}")

    schema_ready = ensure_schema.submit()
    locations = get_locations.submit(wait_for=[schema_ready]).result()

    futures = [
        process_source.submit(source, loc)
        for loc in locations
        for source in sources
    ]
    # Collect every result without stopping at the first failure.
    results = [f.result(raise_on_failure=False) for f in futures]
    failures = [r for r in results if isinstance(r, BaseException)]
    if failures:
        raise RuntimeError(
            f"{len(failures)} of {len(results)} source runs failed: "
            + "; ".join(str(f) for f in failures)
        )
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Run or schedule the UQU ETL flow.")
    sub = parser.add_subparsers(dest="command", required=True)
    run_cmd = sub.add_parser("run", help="run the flow once now")
    run_cmd.add_argument("--sources", nargs="+", choices=list(SOURCES))
    sub.add_parser("serve", help="start the hourly and daily schedules")
    args = parser.parse_args()

    if args.command == "run":
        for line in etl_flow(args.sources):
            print(line)
    else:
        hourly = etl_flow.to_deployment(
            name="hourly-weather-air-quality",
            cron="5 * * * *",
            parameters={"sources": HOURLY_SOURCES},
        )
        daily = etl_flow.to_deployment(
            name="daily-flood-solar",
            cron="30 3 * * *",
            parameters={"sources": DAILY_SOURCES},
        )
        serve(hourly, daily)


if __name__ == "__main__":
    main()
