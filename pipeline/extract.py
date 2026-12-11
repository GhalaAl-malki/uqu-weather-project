"""
Extract stage: call the four data sources and return their raw JSON responses.

This module only *fetches*. It does not clean, reshape or validate anything;
that is the job of the transform stage. Keeping the raw response untouched
here means we can always see exactly what a source sent us (provenance), and
we can save real responses as test fixtures.

Sources (same endpoints and variables that Ghala Al-Malki verified in Step 1):

    weather      Open-Meteo Forecast API      hourly   temperature, rain, wind, visibility
    air_quality  Open-Meteo Air Quality API   hourly   PM10, PM2.5
    flood        Open-Meteo Flood API         daily    river discharge
    solar        NASA POWER hourly API        hourly   all-sky surface shortwave radiation

Changes compared with Ghala Al-Malki's ingest.py, found during the Step 1 review:
    * NASA POWER is requested with time-standard=UTC. Without it the API answers
      in Local Solar Time, while ingest.py treated the timestamps as UTC.
    * NASA POWER uses a 150-day look-back window instead of a fixed 3-day
      window ending 7 days ago. Measured on 2026-12-02 with
      tools/check_nasa_latency.py, the newest real hourly value was
      2026-08-31 23:00 UTC (92 days old), and the data ended exactly at a month
      boundary, so the source (SYN1DEG) appears to be published in monthly
      batches about three months late. Re-fetching 150 days every run covers
      that lag plus the next batch, and the upsert fills hours that were still
      missing (-999) in earlier runs.
    * Only errors that can succeed on a retry are retried: network failures,
      timeouts, HTTP 429 (rate limited) and 5xx (server errors). A 4xx error
      such as 400 Bad Request means our request is wrong, so it fails at once.

Usage:
    python -m pipeline.extract                 # fetch all sources, print a summary
    python -m pipeline.extract --save-samples  # also save each response to tests/fixtures/
"""
from __future__ import annotations

import argparse
import json
import logging
import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable

import requests
from sqlalchemy import text
from sqlalchemy.engine import Engine

from pipeline.config import PROJECT_ROOT, Settings, load_settings
from pipeline.db import get_engine

logger = logging.getLogger(__name__)

FIXTURES_DIR = PROJECT_ROOT / "tests" / "fixtures"

# Identify the project politely in every request (good practice for public APIs).
USER_AGENT = "uqu-weather-project/1.0 (Umm Al-Qura University, Data Engineering course)"

# HTTP status codes worth retrying: rate limited, or a temporary server problem.
RETRYABLE_STATUS = {429, 500, 502, 503, 504}

# How far back each source is requested on every run. Re-fetching a window
# that overlaps the previous run is deliberate: it catches late corrections,
# and the upsert in the load stage makes the overlap harmless (no duplicates).
WEATHER_PAST_DAYS = 2
AIR_QUALITY_PAST_DAYS = 2
FLOOD_PAST_DAYS = 7
# NASA POWER hourly solar lags about 92 days (measured 2026-12-02); 150 days
# covers the lag plus one more monthly batch. See tools/check_nasa_latency.py.
SOLAR_LOOKBACK_DAYS = 150


class ExtractError(RuntimeError):
    """Raised when a source cannot be fetched."""


# ----------------------------------------------------------------------------
# Data structures
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class Location:
    """One row of Amerah Hassanien's locations table."""
    location_id: int
    name: str
    latitude: float
    longitude: float


@dataclass(frozen=True)
class RawExtract:
    """The untouched response of one source for one location, plus provenance."""
    source: str
    location_id: int
    url: str
    params: dict[str, Any]
    fetched_at: datetime
    payload: dict[str, Any]


# ----------------------------------------------------------------------------
# Locations come from the database (single source of truth)
# ----------------------------------------------------------------------------
def load_locations(engine: Engine) -> list[Location]:
    """Read every location from the locations table.

    The pipeline is data-driven: adding a new campus is one INSERT into
    locations, with no code change.
    """
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT location_id, location_name, latitude, longitude "
                "FROM public.locations ORDER BY location_id"
            )
        ).all()
    if not rows:
        raise ExtractError("The locations table is empty; nothing to fetch.")
    return [
        Location(int(r.location_id), r.location_name, float(r.latitude), float(r.longitude))
        for r in rows
    ]


# ----------------------------------------------------------------------------
# HTTP with retries
# ----------------------------------------------------------------------------
def fetch_json(
    url: str,
    params: dict[str, Any],
    *,
    timeout: int,
    max_retries: int,
    session: requests.Session | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """GET a URL and return the decoded JSON, retrying only recoverable errors.

    Back-off between attempts doubles each time (1 s, 2 s, 4 s, ...). If the
    server sends a Retry-After header with a 429, we wait that long instead.
    ``session`` and ``sleep`` can be replaced in unit tests.
    """
    http = session or requests.Session()
    last_error: Exception | None = None

    for attempt in range(1, max_retries + 1):
        try:
            response = http.get(
                url, params=params, timeout=timeout, headers={"User-Agent": USER_AGENT}
            )
        except (requests.ConnectionError, requests.Timeout) as exc:
            last_error = exc
            wait = 2 ** (attempt - 1)
            logger.warning("Attempt %d/%d to %s failed (%s)",
                           attempt, max_retries, url, type(exc).__name__)
        else:
            if response.status_code == 200:
                try:
                    return response.json()
                except ValueError as exc:
                    raise ExtractError(f"{url} returned invalid JSON") from exc

            if response.status_code not in RETRYABLE_STATUS:
                # A client error will not fix itself: fail immediately.
                raise ExtractError(
                    f"{url} returned HTTP {response.status_code}: {response.text[:300]}"
                )

            last_error = ExtractError(f"HTTP {response.status_code}")
            retry_after = response.headers.get("Retry-After", "")
            wait = int(retry_after) if retry_after.isdigit() else 2 ** (attempt - 1)
            logger.warning("Attempt %d/%d to %s got HTTP %d",
                           attempt, max_retries, url, response.status_code)

        if attempt < max_retries:
            logger.info("Retrying in %ss", wait)
            sleep(wait)

    raise ExtractError(f"Giving up on {url} after {max_retries} attempts") from last_error


# ----------------------------------------------------------------------------
# Request definitions, one per source
# ----------------------------------------------------------------------------
def weather_request(loc: Location, settings: Settings, today: date) -> tuple[str, dict]:
    return "https://api.open-meteo.com/v1/forecast", {
        "latitude": loc.latitude,
        "longitude": loc.longitude,
        "hourly": "temperature_2m,rain,precipitation,wind_speed_10m,visibility",
        "timezone": settings.timezone,
        "past_days": WEATHER_PAST_DAYS,
        "forecast_days": 1,  # today only; hours after "now" are dropped in transform
    }


def air_quality_request(loc: Location, settings: Settings, today: date) -> tuple[str, dict]:
    return "https://air-quality-api.open-meteo.com/v1/air-quality", {
        "latitude": loc.latitude,
        "longitude": loc.longitude,
        "hourly": "pm10,pm2_5",
        "timezone": settings.timezone,
        "past_days": AIR_QUALITY_PAST_DAYS,
        "forecast_days": 1,
    }


def flood_request(loc: Location, settings: Settings, today: date) -> tuple[str, dict]:
    return "https://flood-api.open-meteo.com/v1/flood", {
        "latitude": loc.latitude,
        "longitude": loc.longitude,
        "daily": "river_discharge",
        "past_days": FLOOD_PAST_DAYS,
        "forecast_days": 1,
    }


def solar_request(loc: Location, settings: Settings, today: date) -> tuple[str, dict]:
    start = today - timedelta(days=SOLAR_LOOKBACK_DAYS)
    return "https://power.larc.nasa.gov/api/temporal/hourly/point", {
        "parameters": "ALLSKY_SFC_SW_DWN",
        "community": "RE",
        "longitude": loc.longitude,
        "latitude": loc.latitude,
        "start": start.strftime("%Y%m%d"),
        "end": today.strftime("%Y%m%d"),
        "format": "JSON",
        "time-standard": "UTC",
    }


SOURCES: dict[str, Callable[[Location, Settings, date], tuple[str, dict]]] = {
    "weather": weather_request,
    "air_quality": air_quality_request,
    "flood": flood_request,
    "solar": solar_request,
}


def extract_source(
    source: str,
    loc: Location,
    settings: Settings,
    *,
    session: requests.Session | None = None,
    today: date | None = None,
) -> RawExtract:
    """Fetch one source for one location and wrap it with provenance details."""
    build_request = SOURCES[source]
    today = today or datetime.now(timezone.utc).date()
    url, params = build_request(loc, settings, today)
    logger.info("Fetching %s for location %d (%s)", source, loc.location_id, loc.name)
    payload = fetch_json(
        url,
        params,
        timeout=settings.http_timeout_seconds,
        max_retries=settings.http_max_retries,
        session=session,
    )
    return RawExtract(
        source=source,
        location_id=loc.location_id,
        url=url,
        params=params,
        fetched_at=datetime.now(timezone.utc),
        payload=payload,
    )


# ----------------------------------------------------------------------------
# Command-line helper: fetch everything once and summarise the structure
# ----------------------------------------------------------------------------
def _describe(payload: dict[str, Any]) -> str:
    """One-line summary of a response's top-level structure."""
    parts = []
    for key, value in payload.items():
        if isinstance(value, dict):
            parts.append(f"{key}{{{', '.join(list(value)[:6])}}}")
        elif isinstance(value, list):
            parts.append(f"{key}[{len(value)}]")
        else:
            parts.append(key)
    return ", ".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch raw data from all sources.")
    parser.add_argument(
        "--save-samples",
        action="store_true",
        help="save each raw response to tests/fixtures/ for inspection and unit tests",
    )
    args = parser.parse_args()

    settings = load_settings()
    logging.basicConfig(level=settings.log_level,
                        format="%(asctime)s %(levelname)s %(message)s")
    locations = load_locations(get_engine(settings))
    session = requests.Session()

    for loc in locations:
        for source in SOURCES:
            raw = extract_source(source, loc, settings, session=session)
            logger.info("  %s OK: %s", source, _describe(raw.payload))
            if args.save_samples:
                FIXTURES_DIR.mkdir(parents=True, exist_ok=True)
                path = FIXTURES_DIR / f"{source}_sample.json"
                sample = {
                    "url": raw.url,
                    "params": raw.params,
                    "fetched_at": raw.fetched_at.isoformat(),
                    "payload": raw.payload,
                }
                path.write_text(json.dumps(sample, indent=2), encoding="utf-8")
                logger.info("  saved %s", path.relative_to(PROJECT_ROOT))


if __name__ == "__main__":
    main()
