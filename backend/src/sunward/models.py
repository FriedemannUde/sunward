"""Domain model (see docs/concept.md §5). Single source of truth for the API contract."""

import datetime as dt
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class PlaceKind(StrEnum):
    TOWN = "town"
    PEAK = "peak"
    STATION = "station"


class Place(Frozen):
    id: str = Field(min_length=1, pattern=r"^[a-z0-9-]+$")
    name: str = Field(min_length=1)
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    elevation_m: float | None = None
    kind: PlaceKind
    population: int | None = Field(default=None, ge=0)
    country_code: str | None = Field(default=None, pattern=r"^[A-Z]{2}$")
    source_id: str


class Origin(Frozen):
    """Start location: a known place or free coordinates."""

    id: str
    name: str
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


class ForecastRun(Frozen):
    """Provenance of a forecast; see docs/decisions/0005-forecast-provenance.md."""

    model: str
    reference_model: str
    reference_run: dt.datetime
    fetched_at: dt.datetime


class DailyWeather(Frozen):
    place_id: str
    date: dt.date
    sunshine_h: float = Field(ge=0, le=24)
    daylight_h: float = Field(ge=0, le=24)
    tmax_c: float
    tmin_c: float
    precipitation_mm: float = Field(ge=0)
    precipitation_h: float = Field(ge=0, le=24)
    gust_max_kmh: float = Field(ge=0)


class Forecast(Frozen):
    run: ForecastRun
    weather: list[DailyWeather]


class PlaceDay(Frozen):
    place: Place
    weather: DailyWeather


class Day(Frozen):
    """All places with data for one date: the unit served as `days/{date}/places.json`."""

    date: dt.date
    run: ForecastRun
    places: list[PlaceDay]


class DayIndex(Frozen):
    """`days/index.json`: the dates of the current forecast."""

    run: ForecastRun
    dates: list[dt.date]


class TravelTime(Frozen):
    origin_id: str
    place_id: str
    minutes: int = Field(ge=0)
    source: Literal["estimate", "routing"]


class NoteKind(StrEnum):
    WET = "wet"
    GUSTY = "gusty"
    SUNNY = "sunny"
    DULL = "dull"
    MIXED = "mixed"


class Note(Frozen):
    kind: NoteKind
    value: float | None = None


class RankedPlace(Frozen):
    place: Place
    weather: DailyWeather
    sun_share: float = Field(ge=0)
    note: Note
    travel: TravelTime


class DayRanking(Frozen):
    date: dt.date
    run: ForecastRun
    origin: Origin
    max_drive_minutes: int
    places: list[RankedPlace]
