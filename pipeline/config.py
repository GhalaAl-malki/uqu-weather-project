"""
Central configuration for the pipeline.

Every setting is read from an environment variable. For local development the
variables are loaded from a ``.env`` file in the project root (see
``.env.example``). Nothing machine-specific or secret is hard-coded here, so the
same code runs unchanged on any teammate's laptop or inside Docker.

The campus coordinates are deliberately NOT configured here: they already live
in Amerah Hassanien's ``locations`` table, which is the single source of truth.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load .env if it exists. Variables already set in the environment win,
# which is how Docker will pass settings in later.
load_dotenv(PROJECT_ROOT / ".env", override=False)


class ConfigError(RuntimeError):
    """Raised when a required setting is missing or invalid."""


def _require(name: str) -> str:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        raise ConfigError(
            f"Missing required setting '{name}'. "
            "Copy .env.example to .env and fill it in."
        )
    return value.strip()


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"Setting '{name}' must be an integer, got {raw!r}") from exc


@dataclass(frozen=True)
class DatabaseSettings:
    host: str
    port: int
    name: str
    user: str
    password: str


@dataclass(frozen=True)
class Settings:
    database: DatabaseSettings
    timezone: str
    http_timeout_seconds: int
    http_max_retries: int
    log_level: str


def load_settings() -> Settings:
    """Read all settings from the environment and validate them."""
    database = DatabaseSettings(
        host=os.getenv("DB_HOST", "localhost"),
        port=_get_int("DB_PORT", 5432),
        name=os.getenv("DB_NAME", "uqu_weather_db"),
        user=os.getenv("DB_USER", "postgres"),
        password=_require("DB_PASSWORD"),
    )
    return Settings(
        database=database,
        timezone=os.getenv("PIPELINE_TIMEZONE", "Asia/Riyadh"),
        http_timeout_seconds=_get_int("HTTP_TIMEOUT_SECONDS", 30),
        http_max_retries=_get_int("HTTP_MAX_RETRIES", 3),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
    )
