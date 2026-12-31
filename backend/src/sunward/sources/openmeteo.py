"""Open-Meteo forecast client: batching, rate limiting, retry and a per-place cache.

The cache holds one entry per place and reference-model run, so a repeated ingest
within a run fetches nothing and a catalogue change fetches only the new places.
Entries of older runs are removed when a new run is seen.
"""

import datetime as dt
import itertools
import logging
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from typing import Annotated, Any, Self

import httpx
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError, model_validator

from sunward.cache import JsonCache, cache_key
from sunward.models import (
    HOURS_PER_DAY,
    DailyWeather,
    Forecast,
    ForecastRun,
    HourlyWeather,
    Place,
)

log = logging.getLogger(__name__)

# More than 10 variables count as more than one call per location. Daily sunshine
# (`hour_sunshine_h`) and precipitation are therefore derived from the hours.
DAILY_VARIABLES = (
    "daylight_duration",
    "temperature_2m_max",
    "temperature_2m_min",
    "wind_gusts_10m_max",
)
HOURLY_VARIABLES = (
    "sunshine_duration",
    "cloud_cover",
    "temperature_2m",
    "precipitation",
    "weather_code",
    "is_day",
)
# Open-Meteo snaps coordinates to the model grid; a larger offset means a mismatched response.
MAX_GRID_OFFSET_DEG = 0.25
CACHE_NAMESPACE = "openmeteo"


class OpenMeteoError(RuntimeError):
    pass


@dataclass(frozen=True)
class OpenMeteoConfig:
    base_url: str = "https://api.open-meteo.com"
    model: str = "best_match"
    reference_model: str = "dwd_icon_d2"
    timezone: str = "Europe/Berlin"
    forecast_days: int = 7
    batch_size: int = 100
    # The free tier allows ~600 location-calls per minute; stay below it.
    locations_per_minute: int = 500
    retry_delays_s: tuple[float, ...] = (5, 15, 60, 60)
    # A failed connect sends no request and uses no quota, so it is retried more often.
    connect_retry_delays_s: tuple[float, ...] = (5, 5, 15, 15, 30, 30, 60, 60)
    max_retry_after_s: float = 120
    timeout_s: float = 60
    connect_timeout_s: float = 5


class _Daily(BaseModel):
    model_config = ConfigDict(extra="ignore")

    time: list[dt.date]
    daylight_duration: list[float | None]
    temperature_2m_max: list[float | None]
    temperature_2m_min: list[float | None]
    wind_gusts_10m_max: list[float | None]

    @model_validator(mode="after")
    def _aligned(self) -> Self:
        n = len(self.time)
        if any(len(getattr(self, v)) != n for v in DAILY_VARIABLES):
            raise ValueError("daily arrays differ in length")
        return self


class _Hourly(BaseModel):
    model_config = ConfigDict(extra="ignore")

    time: list[dt.datetime]  # local time of the configured timezone
    sunshine_duration: list[Annotated[float, Field(ge=0, le=3600)] | None]
    cloud_cover: list[Annotated[float, Field(ge=0, le=100)] | None]
    temperature_2m: list[float | None]
    precipitation: list[float | None]
    weather_code: list[int | None]
    is_day: list[bool | None]

    @model_validator(mode="after")
    def _aligned(self) -> Self:
        n = len(self.time)
        if any(len(getattr(self, v)) != n for v in HOURLY_VARIABLES):
            raise ValueError("hourly arrays differ in length")
        return self


class _Location(BaseModel):
    model_config = ConfigDict(extra="ignore")

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    daily: _Daily
    hourly: _Hourly


class _Meta(BaseModel):
    model_config = ConfigDict(extra="ignore")

    last_run_initialisation_time: int = Field(gt=0)


_LOCATIONS = TypeAdapter(list[_Location])


class _CachedLocation(BaseModel):
    fetched_at: dt.datetime
    location: _Location


class OpenMeteoClient:
    def __init__(
        self,
        http: httpx.Client,
        cache: JsonCache,
        config: OpenMeteoConfig | None = None,
        *,
        sleep: Callable[[float], None] = time.sleep,
        monotonic: Callable[[], float] = time.monotonic,
        now: Callable[[], dt.datetime] = lambda: dt.datetime.now(dt.UTC),
    ) -> None:
        self.http = http
        self.cache = cache
        self.config = config or OpenMeteoConfig()
        self._sleep = sleep
        self._monotonic = monotonic
        self._now = now
        self._next_request_at = 0.0

    def forecast(self, places: Sequence[Place]) -> Forecast:
        """Daily and hourly forecast for all places; days with missing values are dropped.

        Places cached for the current reference run are not fetched again. `fetched_at`
        is the earliest fetch of any place, so it never overstates freshness.
        """
        reference_run = self.reference_run()
        run_id = reference_run.strftime("%Y%m%dT%H%MZ")
        if removed := self.cache.prune(CACHE_NAMESPACE, keep=run_id):
            log.info("removed %d cache entries of older runs", removed)
        namespace = f"{CACHE_NAMESPACE}/{run_id}"

        found: dict[int, _CachedLocation] = {}
        missing: list[int] = []
        for i, place in enumerate(places):
            if (entry := self._cached(namespace, place)) is not None:
                found[i] = entry
            else:
                missing.append(i)
        log.info("%d places cached, %d to fetch", len(found), len(missing))

        size = self.config.batch_size
        for start in range(0, len(missing), size):
            batch = missing[start : start + size]
            fetched_at, locations = self._fetch([places[i] for i in batch])
            for i, location in zip(batch, locations, strict=True):
                entry = _CachedLocation(fetched_at=fetched_at, location=location)
                key = self._key(places[i])
                self.cache.put(namespace, key, entry.model_dump_json().encode())
                found[i] = entry

        days = [day for i, place in enumerate(places) for day in _days(place, found[i].location)]
        run = ForecastRun(
            model=self.config.model,
            reference_model=self.config.reference_model,
            reference_run=reference_run,
            fetched_at=min((e.fetched_at for e in found.values()), default=self._now()),
        )
        return Forecast(run=run, weather=[d for d, _ in days], hours=[h for _, h in days])

    def reference_run(self) -> dt.datetime:
        """Initialisation time of the latest reference-model run."""
        url = f"{self.config.base_url}/data/{self.config.reference_model}/static/meta.json"
        response = self._get(url, params={}, locations=0)
        try:
            meta = _Meta.model_validate_json(response.content)
        except ValidationError as e:
            raise OpenMeteoError(f"invalid model metadata: {e.error_count()} errors") from e
        return dt.datetime.fromtimestamp(meta.last_run_initialisation_time, dt.UTC)

    def _cached(self, namespace: str, place: Place) -> _CachedLocation | None:
        key = self._key(place)
        if (raw := self.cache.get(namespace, key)) is None:
            return None
        try:
            entry = _CachedLocation.model_validate_json(raw)
            _check_alignment([place], [entry.location])
        except (ValidationError, OpenMeteoError):
            log.warning("ignoring invalid cache entry %s", key)
            return None
        return entry

    def _key(self, place: Place) -> str:
        """Coordinates and query, so a moved place or a changed request is a miss."""
        return cache_key({"lat": f"{place.lat:.4f}", "lon": f"{place.lon:.4f}", **self._query()})

    def _fetch(self, batch: Sequence[Place]) -> tuple[dt.datetime, list[_Location]]:
        log.info("fetching forecasts for %d places", len(batch))
        params = {
            "latitude": ",".join(f"{p.lat:.4f}" for p in batch),
            "longitude": ",".join(f"{p.lon:.4f}" for p in batch),
            **self._query(),
        }
        response = self._get(f"{self.config.base_url}/v1/forecast", params, locations=len(batch))
        fetched_at = self._now()
        locations = _parse_locations(response)
        _check_alignment(batch, locations)
        return fetched_at, locations

    def _query(self) -> dict[str, str]:
        params = {
            "daily": ",".join(DAILY_VARIABLES),
            "hourly": ",".join(HOURLY_VARIABLES),
            "timezone": self.config.timezone,
            "forecast_days": str(self.config.forecast_days),
        }
        if self.config.model != "best_match":
            params["models"] = self.config.model
        return params

    def _get(self, url: str, params: dict[str, str], *, locations: int) -> httpx.Response:
        timeout = httpx.Timeout(self.config.timeout_s, connect=self.config.connect_timeout_s)
        retries = iter(self.config.retry_delays_s)
        connect_retries = iter(self.config.connect_retry_delays_s)
        for attempt in itertools.count(1):
            self._throttle(locations)
            try:
                response = self.http.get(
                    url,
                    params=params,
                    timeout=timeout,
                    follow_redirects=True,
                )
            except httpx.TransportError as e:
                problem = type(e).__name__
                retry_after = None
                connecting = isinstance(e, httpx.ConnectTimeout | httpx.ConnectError)
                delay = next(connect_retries if connecting else retries, None)
            else:
                if response.is_success:
                    return response
                if response.status_code != 429 and response.status_code < 500:
                    raise OpenMeteoError(f"HTTP {response.status_code}: {_reason(response)}")
                problem = f"HTTP {response.status_code}"
                retry_after = _retry_after(response)
                delay = next(retries, None)
            if delay is None:
                raise OpenMeteoError(f"giving up after {attempt} attempts: {problem}")
            delay = max(delay, min(retry_after or 0, self.config.max_retry_after_s))
            log.warning("open-meteo %s; retrying in %.0f s", problem, delay)
            self._sleep(delay)
        raise AssertionError("unreachable")

    def _throttle(self, locations: int) -> None:
        wait = self._next_request_at - self._monotonic()
        if wait > 0:
            self._sleep(wait)
        self._next_request_at = (
            self._monotonic() + locations * 60 / self.config.locations_per_minute
        )


def _parse_locations(response: httpx.Response) -> list[_Location]:
    try:
        body = response.json()
        # A single location comes back as an object, several as a list.
        return _LOCATIONS.validate_python(body if isinstance(body, list) else [body])
    except (ValueError, ValidationError) as e:
        raise OpenMeteoError("invalid forecast response") from e


def _check_alignment(batch: Sequence[Place], locations: list[_Location]) -> None:
    if len(locations) != len(batch):
        raise OpenMeteoError(f"expected {len(batch)} locations, got {len(locations)}")
    for place, loc in zip(batch, locations, strict=True):
        if (
            abs(place.lat - loc.latitude) > MAX_GRID_OFFSET_DEG
            or abs(place.lon - loc.longitude) > MAX_GRID_OFFSET_DEG
        ):
            raise OpenMeteoError(f"response location does not match place {place.id}")


def hour_sunshine_h(sunshine_s: float, cloud_cover_pct: float) -> float:
    """Sunshine of one hour: Open-Meteo's radiation-based duration, capped by the cloud-free sky.

    Open-Meteo counts an hour as sunny when direct normal irradiance exceeds 120 W/m²,
    derived from direct radiation on the horizontal divided by the sine of the sun's
    elevation. With the sun low, as all day in winter, a few W/m² under full overcast
    pass that threshold and count as a full hour of sun. An hour is at most as sunny as
    its share of cloud-free sky.
    """
    return min(sunshine_s / 3600, 1 - cloud_cover_pct / 100)


def _days(place: Place, location: _Location) -> Iterator[tuple[DailyWeather, HourlyWeather]]:
    """Every complete day, so a place with daily values always has its hours too."""
    for i, date in enumerate(location.daily.time):
        hours = [k for k, at in enumerate(location.hourly.time) if at.date() == date]
        day: dict[str, Any] = {v: getattr(location.daily, v)[i] for v in DAILY_VARIABLES}
        hour: dict[str, list[Any]] = {
            v: [getattr(location.hourly, v)[k] for k in hours] for v in HOURLY_VARIABLES
        }
        incomplete = None in day.values() or any(None in values for values in hour.values())
        if incomplete or len(hours) != HOURS_PER_DAY:
            log.info("missing values for %s on %s; skipped", place.id, date)
            continue
        sunshine = map(hour_sunshine_h, hour["sunshine_duration"], hour["cloud_cover"])
        try:
            yield (
                DailyWeather(
                    place_id=place.id,
                    date=date,
                    sunshine_h=sum(sunshine),
                    daylight_h=day["daylight_duration"] / 3600,
                    tmax_c=day["temperature_2m_max"],
                    tmin_c=day["temperature_2m_min"],
                    precipitation_mm=sum(hour["precipitation"]),
                    precipitation_h=sum(mm > 0 for mm in hour["precipitation"]),
                    gust_max_kmh=day["wind_gusts_10m_max"],
                ),
                HourlyWeather(
                    place_id=place.id,
                    date=date,
                    temperature_c=hour["temperature_2m"],
                    cloud_cover_pct=hour["cloud_cover"],
                    precipitation_mm=hour["precipitation"],
                    weather_code=hour["weather_code"],
                    is_day=hour["is_day"],
                ),
            )
        except ValidationError as e:
            log.warning("implausible values for %s on %s; skipped (%s)", place.id, date, e)


def _reason(response: httpx.Response) -> str:
    try:
        reason = response.json().get("reason", "")
    except (ValueError, AttributeError):
        reason = ""
    return str(reason)[:200] or response.reason_phrase


def _retry_after(response: httpx.Response) -> float | None:
    value = response.headers.get("Retry-After", "")
    return float(value) if value.isdigit() else None
