"""Shared pytest fixtures: the real API responses saved by
``python -m pipeline.extract --save-samples`` on 2026-12-02."""
from __future__ import annotations

import copy
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"

# The moment the samples were fetched. Using a fixed "now" makes every test
# reproducible: the same hours count as future no matter when tests run.
SAMPLE_NOW_UTC = datetime(2026, 12, 2, 11, 33, tzinfo=timezone.utc)   # 14:33 Riyadh


def _load(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}_sample.json").read_text(encoding="utf-8"))["payload"]


@pytest.fixture
def now_utc() -> datetime:
    return SAMPLE_NOW_UTC


@pytest.fixture
def weather_payload() -> dict:
    return copy.deepcopy(_load("weather"))


@pytest.fixture
def air_quality_payload() -> dict:
    return copy.deepcopy(_load("air_quality"))


@pytest.fixture
def flood_payload() -> dict:
    return copy.deepcopy(_load("flood"))


@pytest.fixture
def solar_payload() -> dict:
    return copy.deepcopy(_load("solar"))
