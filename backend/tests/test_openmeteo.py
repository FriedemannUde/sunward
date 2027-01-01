import datetime as dt
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest
from conftest import make_place

from sunward import http
from sunward.cache import JsonCache
from sunward.models import Place
from sunward.sources.openmeteo import (
    DAILY_VARIABLES,
    HOURLY_VARIABLES,
    OpenMeteoClient,
    OpenMeteoConfig,
    OpenMeteoError,
    hour_sunshine_h,
)

RUN_EPOCH = 1796644800  # 2026-12-07 12:00 UTC
DATES = ["2026-12-12", "2026-12-13"]
Handler = Callable[[httpx.Request], httpx.Response]


def hours(*sunny: tuple[float, float]) -> tuple[list[float], list[float]]:
    """One day of hourly sunshine seconds and cloud cover: `sunny` from 09:00, overcast else."""
    sun = [0.0] * 24
    cloud = [100.0] * 24
    for i, (s, c) in enumerate(sunny):
        sun[9 + i], cloud[9 + i] = s, c
    return sun, cloud


def hourly(**overrides: list[Any]) -> dict[str, list[Any]]:
    """12.12.: 7 clear hours and half an hour of sun, dry; 13.12.: one hour of sun at 60 % cloud,
    1.5 mm from 09:00 to 12:00."""
    sun1, cloud1 = hours(*[(3600.0, 0.0)] * 7, (1800.0, 0.0))
    sun2, cloud2 = hours((3600.0, 60.0), (3600.0, 60.0), (3600.0, 100.0))
    values: dict[str, list[Any]] = {
        "time": [f"{day}T{h:02d}:00" for day in DATES for h in range(24)],
        "sunshine_duration": sun1 + sun2,
        "cloud_cover": cloud1 + cloud2,
        "temperature_2m": [-2.5] * 24 + [1.4] * 24,
        "precipitation": [0.0] * 33 + [0.5, 0.9, 0.1] + [0.0] * 12,
        "weather_code": [0] * 24 + [61] * 24,
        "is_day": [int(8 <= h < 16) for _ in DATES for h in range(24)],
    }
    return values | overrides


def location(
    lat: float, lon: float, hours: dict[str, list[Any]] | None = None, **overrides: list[Any]
) -> dict[str, Any]:
    daily: dict[str, list[Any]] = {
        "time": DATES,
        "daylight_duration": [30600.0, 30600.0],
        "temperature_2m_max": [2.0, 1.0],
        "temperature_2m_min": [-5.0, -3.0],
        "wind_gusts_10m_max": [20.0, 40.0],
    }
    daily.update(overrides)
    return {
        "latitude": lat + 0.01,
        "longitude": lon - 0.01,
        "elevation": 700,
        "daily": daily,
        "hourly": hours or hourly(),
    }


class FakeApi:
    """Serves meta.json and forecast batches; records forecast requests."""

    def __init__(self, failures: list[int] | None = None) -> None:
        self.failures = failures or []
        self.run_epoch = RUN_EPOCH
        self.forecast_calls: list[httpx.Request] = []
        self.override: dict[str, list[Any]] = {}
        self.hourly: dict[str, list[Any]] | None = None

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("meta.json"):
            return httpx.Response(200, json={"last_run_initialisation_time": self.run_epoch})
        self.forecast_calls.append(request)
        if self.failures:
            return httpx.Response(self.failures.pop(0), json={"error": True, "reason": "x"})
        lats = [float(v) for v in request.url.params["latitude"].split(",")]
        lons = [float(v) for v in request.url.params["longitude"].split(",")]
        body = [
            location(a, o, self.hourly, **self.override) for a, o in zip(lats, lons, strict=True)
        ]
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
    forecast = c.forecast(places(1))
    assert [r.date.isoformat() for r in forecast.weather] == DATES
    first, second = forecast.weather
    assert first.sunshine_h == 7.5
    assert second.sunshine_h == 0.8  # 0.4 h twice at 60 % cloud, nothing under full overcast
    assert first.daylight_h == 8.5
    assert (first.precipitation_mm, first.precipitation_h) == (0.0, 0)
    assert (second.precipitation_mm, second.precipitation_h) == (1.5, 3)
    assert forecast.run.reference_run == dt.datetime(2026, 12, 7, 12, tzinfo=dt.UTC)
    assert forecast.run.model == "best_match"
    assert forecast.run.fetched_at == dt.datetime(2026, 12, 7, 15, tzinfo=dt.UTC)


def test_every_day_has_its_hours(tmp_path: Path) -> None:
    forecast = client(FakeApi(), tmp_path)[0].forecast(places(1))
    assert [(h.place_id, h.date.isoformat()) for h in forecast.hours] == [("p0", d) for d in DATES]
    first, second = forecast.hours
    assert first.temperature_c == [-3] * 24
    assert first.is_day.index(True) == 8
    assert second.precipitation_mm[8:13] == [0.0, 0.5, 0.9, 0.1, 0.0]
    assert second.cloud_cover_pct[8:12] == [100, 60, 60, 100]
    assert set(second.weather_code) == {61}


def test_a_request_counts_as_one_call_per_location() -> None:
    assert len(DAILY_VARIABLES) + len(HOURLY_VARIABLES) <= 10


def test_batches_requests_and_throttles(tmp_path: Path) -> None:
    api = FakeApi()
    c, sleeps = client(api, tmp_path, batch_size=2, locations_per_minute=60)
    forecast = c.forecast(places(5))
    assert len(api.forecast_calls) == 3
    assert len(forecast.weather) == 10
    params = api.forecast_calls[0].url.params
    assert params["daily"] == ",".join(DAILY_VARIABLES)
    assert params["hourly"] == ",".join(HOURLY_VARIABLES)
    assert "models" not in params
    assert sleeps == [2.0, 2.0]  # 2 locations at 60/min before each following batch


def test_cache_avoids_second_request(tmp_path: Path) -> None:
    api = FakeApi()
    client(api, tmp_path)[0].forecast(places(3))
    client(api, tmp_path)[0].forecast(places(3))
    assert len(api.forecast_calls) == 1


def test_added_places_are_the_only_ones_fetched(tmp_path: Path) -> None:
    api = FakeApi()
    client(api, tmp_path)[0].forecast(places(3))
    added = make_place("new", 46.9, 10.5)
    forecast = client(api, tmp_path)[0].forecast([added, *places(4)])
    assert len(api.forecast_calls) == 2
    second = api.forecast_calls[1].url.params
    assert second["latitude"] == "46.9000,47.3000"  # the new place and p3, not p0..p2
    assert {r.place_id for r in forecast.weather} == {"new", "p0", "p1", "p2", "p3"}


def test_new_run_refetches_and_prunes_older_runs(tmp_path: Path) -> None:
    api = FakeApi()
    legacy = tmp_path / "openmeteo" / "batch-from-an-old-layout.json"
    legacy.parent.mkdir(parents=True)
    legacy.write_text("{}")
    client(api, tmp_path)[0].forecast(places(2))
    api.run_epoch = RUN_EPOCH + 3 * 3600
    forecast = client(api, tmp_path)[0].forecast(places(2))
    assert len(api.forecast_calls) == 2
    assert forecast.run.reference_run == dt.datetime(2026, 12, 7, 15, tzinfo=dt.UTC)
    assert [d.name for d in (tmp_path / "openmeteo").iterdir()] == ["20261207T1500Z"]


def test_retries_rate_limit_and_server_errors(tmp_path: Path) -> None:
    api = FakeApi(failures=[429, 503])
    c, sleeps = client(api, tmp_path, retry_delays_s=(5, 15))
    assert len(c.forecast(places(1)).weather) == 2
    assert sleeps == [5, 15]


def test_gives_up_after_retries(tmp_path: Path) -> None:
    c, _ = client(FakeApi(failures=[429, 429, 429]), tmp_path, retry_delays_s=(1, 1))
    with pytest.raises(OpenMeteoError, match="giving up"):
        c.forecast(places(1))


class FlakyConnect:
    """Fails to connect `failures` times, then answers from the API."""

    def __init__(self, api: FakeApi, failures: int) -> None:
        self.api = api
        self.failures = failures
        self.timeouts: list[dict[str, float]] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.timeouts.append(request.extensions["timeout"])
        if self.failures:
            self.failures -= 1
            raise httpx.ConnectTimeout("timed out", request=request)
        return self.api(request)


def test_failed_connects_have_their_own_retries(tmp_path: Path) -> None:
    flaky = FlakyConnect(FakeApi(failures=[429]), failures=3)
    c, sleeps = client(flaky, tmp_path, retry_delays_s=(7,), connect_retry_delays_s=(1, 2, 3))
    assert len(c.forecast(places(1)).weather) == 2
    assert sleeps == [1, 2, 3, 7]


def test_gives_up_when_connecting_keeps_failing(tmp_path: Path) -> None:
    flaky = FlakyConnect(FakeApi(), failures=3)
    c, _ = client(flaky, tmp_path, connect_retry_delays_s=(1, 1))
    with pytest.raises(OpenMeteoError, match="giving up after 3 attempts: ConnectTimeout"):
        c.forecast(places(1))


def test_connecting_times_out_sooner_than_the_answer(tmp_path: Path) -> None:
    flaky = FlakyConnect(FakeApi(), failures=0)
    client(flaky, tmp_path)[0].forecast(places(1))
    assert {(t["connect"], t["read"]) for t in flaky.timeouts} == {(5, 60)}


def test_connection_outlives_the_pause_between_batches() -> None:
    config = OpenMeteoConfig()
    assert config.batch_size * 60 / config.locations_per_minute < http.KEEPALIVE_S


def test_client_error_is_not_retried(tmp_path: Path) -> None:
    api = FakeApi(failures=[400])
    c, _ = client(api, tmp_path)
    with pytest.raises(OpenMeteoError, match="HTTP 400"):
        c.forecast(places(1))
    assert len(api.forecast_calls) == 1


def test_rejects_misaligned_arrays(tmp_path: Path) -> None:
    api = FakeApi()
    api.override = {"daylight_duration": [1.0]}
    with pytest.raises(OpenMeteoError, match="invalid forecast"):
        client(api, tmp_path)[0].forecast(places(1))


def test_rejects_wrong_location_count(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("meta.json"):
            return httpx.Response(200, json={"last_run_initialisation_time": RUN_EPOCH})
        return httpx.Response(200, json=[location(47.0, 11.0)])

    with pytest.raises(OpenMeteoError, match="expected 2"):
        client(handler, tmp_path)[0].forecast(places(2))


def test_skips_days_with_missing_or_implausible_values(tmp_path: Path) -> None:
    api = FakeApi()
    # One missing hour drops the first day, one implausible hour the second.
    api.hourly = hourly(
        cloud_cover=[None] + [100.0] * 47, precipitation=[0.0] * 24 + [-1.0] + [2.0] * 23
    )
    forecast = client(api, tmp_path)[0].forecast(places(1))
    assert (forecast.weather, forecast.hours) == ([], [])


def test_skips_days_without_all_hours(tmp_path: Path) -> None:
    api = FakeApi()
    api.hourly = {name: values[:-1] for name, values in hourly().items()}
    forecast = client(api, tmp_path)[0].forecast(places(1))
    assert [w.date.isoformat() for w in forecast.weather] == DATES[:1]
    assert [h.date.isoformat() for h in forecast.hours] == DATES[:1]


@pytest.mark.parametrize(
    ("sunshine_s", "cloud_cover", "hours_of_sun"),
    [
        (3600, 0, 1.0),  # clear
        (3600, 100, 0.0),  # low winter sun under full overcast
        (3600, 60, 0.4),  # capped by the cloud-free sky
        (900, 20, 0.25),  # radiation is the tighter limit
        (0, 0, 0.0),  # night
    ],
)
def test_hour_sunshine_is_capped_by_cloud_free_sky(
    sunshine_s: float, cloud_cover: float, hours_of_sun: float
) -> None:
    assert hour_sunshine_h(sunshine_s, cloud_cover) == pytest.approx(hours_of_sun)


def test_rejects_out_of_range_hourly_values(tmp_path: Path) -> None:
    api = FakeApi()
    api.hourly = hourly(cloud_cover=[120.0] * 48)
    with pytest.raises(OpenMeteoError, match="invalid forecast"):
        client(api, tmp_path)[0].forecast(places(1))


def test_corrupt_cache_entry_is_refetched(tmp_path: Path) -> None:
    api = FakeApi()
    client(api, tmp_path)[0].forecast(places(1))
    (entry,) = (tmp_path / "openmeteo" / "20261207T1200Z").iterdir()
    entry.write_text(json.dumps({"nonsense": True}))
    assert len(client(api, tmp_path)[0].forecast(places(1)).weather) == 2
    assert len(api.forecast_calls) == 2
