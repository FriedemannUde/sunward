import datetime as dt
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest
from conftest import make_place

from sunward.cache import JsonCache
from sunward.models import Place
from sunward.sources.openmeteo import (
    DAILY_VARIABLES,
    OpenMeteoClient,
    OpenMeteoConfig,
    OpenMeteoError,
)

RUN_EPOCH = 1796644800  # 2026-12-07 12:00 UTC
DATES = ["2026-12-12", "2026-12-13"]
Handler = Callable[[httpx.Request], httpx.Response]


def location(lat: float, lon: float, **overrides: list[Any]) -> dict[str, Any]:
    daily: dict[str, list[Any]] = {
        "time": DATES,
        "sunshine_duration": [27000.0, 3600.0],
        "daylight_duration": [30600.0, 30600.0],
        "temperature_2m_max": [2.0, 1.0],
        "temperature_2m_min": [-5.0, -3.0],
        "precipitation_sum": [0.0, 1.5],
        "precipitation_hours": [0.0, 3.0],
        "wind_gusts_10m_max": [20.0, 40.0],
    }
    daily.update(overrides)
    return {"latitude": lat + 0.01, "longitude": lon - 0.01, "elevation": 700, "daily": daily}


class FakeApi:
    """Serves meta.json and forecast batches; records forecast requests."""

    def __init__(self, failures: list[int] | None = None) -> None:
        self.failures = failures or []
        self.forecast_calls: list[httpx.Request] = []
        self.override: dict[str, list[Any]] = {}

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("meta.json"):
            return httpx.Response(200, json={"last_run_initialisation_time": RUN_EPOCH})
        self.forecast_calls.append(request)
        if self.failures:
            return httpx.Response(self.failures.pop(0), json={"error": True, "reason": "x"})
        lats = [float(v) for v in request.url.params["latitude"].split(",")]
        lons = [float(v) for v in request.url.params["longitude"].split(",")]
        body = [location(a, o, **self.override) for a, o in zip(lats, lons, strict=True)]
        return httpx.Response(200, json=body[0] if len(body) == 1 else body)


class FakeClock:
    """Monotonic clock that advances only when the client sleeps."""

    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


def client(handler: Handler, tmp_path: Path, **config: Any) -> tuple[OpenMeteoClient, list[float]]:
    clock = FakeClock()
    c = OpenMeteoClient(
        httpx.Client(transport=httpx.MockTransport(handler)),
        JsonCache(tmp_path),
        OpenMeteoConfig(**config),
        sleep=clock.sleep,
        monotonic=lambda: clock.now,
        now=lambda: dt.datetime(2026, 12, 7, 15, tzinfo=dt.UTC),
    )
    return c, clock.sleeps


def places(n: int) -> list[Place]:
    return [make_place(f"p{i}", 47.0 + i * 0.1, 11.0) for i in range(n)]


def test_converts_units_and_records_provenance(tmp_path: Path) -> None:
    c, _ = client(FakeApi(), tmp_path)
    forecast = c.daily(places(1))
    assert [r.date.isoformat() for r in forecast.weather] == DATES
    first = forecast.weather[0]
    assert first.sunshine_h == 8  # 7.5 h, rounded half up
    assert first.daylight_h == 8.5
    assert forecast.run.reference_run == dt.datetime(2026, 12, 7, 12, tzinfo=dt.UTC)
    assert forecast.run.model == "best_match"
    assert forecast.run.fetched_at == dt.datetime(2026, 12, 7, 15, tzinfo=dt.UTC)


def test_batches_requests_and_throttles(tmp_path: Path) -> None:
    api = FakeApi()
    c, sleeps = client(api, tmp_path, batch_size=2, locations_per_minute=60)
    forecast = c.daily(places(5))
    assert len(api.forecast_calls) == 3
    assert len(forecast.weather) == 10
    params = api.forecast_calls[0].url.params
    assert params["daily"] == ",".join(DAILY_VARIABLES)
    assert "models" not in params
    assert sleeps == [2.0, 2.0]  # 2 locations at 60/min before each following batch


def test_cache_avoids_second_request(tmp_path: Path) -> None:
    api = FakeApi()
    client(api, tmp_path)[0].daily(places(3))
    client(api, tmp_path)[0].daily(places(3))
    assert len(api.forecast_calls) == 1


def test_retries_rate_limit_and_server_errors(tmp_path: Path) -> None:
    api = FakeApi(failures=[429, 503])
    c, sleeps = client(api, tmp_path, retry_delays_s=(5, 15))
    assert len(c.daily(places(1)).weather) == 2
    assert sleeps == [5, 15]


def test_gives_up_after_retries(tmp_path: Path) -> None:
    c, _ = client(FakeApi(failures=[429, 429, 429]), tmp_path, retry_delays_s=(1, 1))
    with pytest.raises(OpenMeteoError, match="giving up"):
        c.daily(places(1))


def test_client_error_is_not_retried(tmp_path: Path) -> None:
    api = FakeApi(failures=[400])
    c, _ = client(api, tmp_path)
    with pytest.raises(OpenMeteoError, match="HTTP 400"):
        c.daily(places(1))
    assert len(api.forecast_calls) == 1


def test_rejects_misaligned_arrays(tmp_path: Path) -> None:
    api = FakeApi()
    api.override = {"sunshine_duration": [1.0]}
    with pytest.raises(OpenMeteoError, match="invalid forecast"):
        client(api, tmp_path)[0].daily(places(1))


def test_rejects_wrong_location_count(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("meta.json"):
            return httpx.Response(200, json={"last_run_initialisation_time": RUN_EPOCH})
        return httpx.Response(200, json=[location(47.0, 11.0)])

    with pytest.raises(OpenMeteoError, match="expected 2"):
        client(handler, tmp_path)[0].daily(places(2))


def test_skips_days_with_missing_or_implausible_values(tmp_path: Path) -> None:
    api = FakeApi()
    api.override = {"sunshine_duration": [None, 3600.0], "precipitation_sum": [0.0, -1.0]}
    assert client(api, tmp_path)[0].daily(places(1)).weather == []


def test_corrupt_cache_entry_is_refetched(tmp_path: Path) -> None:
    api = FakeApi()
    client(api, tmp_path)[0].daily(places(1))
    (entry,) = (tmp_path / "openmeteo").iterdir()
    entry.write_text(json.dumps({"nonsense": True}))
    assert len(client(api, tmp_path)[0].daily(places(1)).weather) == 2
    assert len(api.forecast_calls) == 2
