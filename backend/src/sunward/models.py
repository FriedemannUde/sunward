"""Domain model (see docs/concept.md §5). Single source of truth for the API contract."""

import datetime as dt
from collections.abc import Callable
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field


def _rounded(digits: int) -> Callable[[Any], Any]:
    """Round half away from zero (7.5 → 8, -2.5 → -3); leave non-numbers to validation."""
    step = Decimal(1).scaleb(-digits)

    def round_value(value: Any) -> Any:
        if isinstance(value, bool) or not isinstance(value, int | float):
            return value
        result = Decimal(str(value)).quantize(step, rounding=ROUND_HALF_UP)
        return int(result) if digits == 0 else float(result)

    return round_value


# Stored precision: what a day decision needs, no more (concept §5).
Whole = Annotated[int, BeforeValidator(_rounded(0))]
Tenth = Annotated[float, BeforeValidator(_rounded(1))]
Coordinate = Annotated[float, BeforeValidator(_rounded(4))]  # ~11 m


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class PlaceKind(StrEnum):
    TOWN = "town"
    PEAK = "peak"
    STATION = "station"


class Place(Frozen):
    id: str = Field(min_length=1, pattern=r"^[a-z0-9-]+$")
    name: str = Field(min_length=1)
    lat: Coordinate = Field(ge=-90, le=90)
    lon: Coordinate = Field(ge=-180, le=180)
    elevation_m: Whole | None = None
    kind: PlaceKind
    population: int | None = Field(default=None, ge=0)
    country_code: str | None = Field(default=None, pattern=r"^[A-Z]{2}$")
    source_id: str


class Origin(Frozen):
    """Start location: a known place or free coordinates."""

    id: str
    name: str
    lat: Coordinate = Field(ge=-90, le=90)
    lon: Coordinate = Field(ge=-180, le=180)


class ForecastRun(Frozen):
    """Provenance of a forecast; see docs/decisions/0005-forecast-provenance.md."""

    model: str
    reference_model: str
    reference_run: dt.datetime
    fetched_at: dt.datetime


class DailyWeather(Frozen):
    place_id: str
    date: dt.date
    sunshine_h: Whole = Field(ge=0, le=24)
    daylight_h: Tenth = Field(ge=0, le=24)  # legend and share denominator
    tmax_c: Whole
    tmin_c: Whole
    precipitation_mm: Tenth = Field(ge=0)  # the wet threshold is 1 mm
    precipitation_h: Whole = Field(ge=0, le=24)
    gust_max_kmh: Whole = Field(ge=0)


class Forecast(Frozen):
    run: ForecastRun
    weather: list[DailyWeather]


class DayWeather(Frozen):
    """`days/{date}/weather.json`: daily values of all places for one date."""

    date: dt.date
    run: ForecastRun
    weather: list[DailyWeather]


class IngestSummary(Frozen):
    started_at: dt.datetime
    finished_at: dt.datetime
    places: int
    requests: dict[str, int]  # per source, including cache-missing retries


class DayIndex(Frozen):
    """`days/index.json`: the dates of the current forecast and how it was made."""

    run: ForecastRun
    dates: list[dt.date]
    ingest: IngestSummary


class PlaceDay(Frozen):
    place: Place
    weather: DailyWeather


class Day(Frozen):
    """One date joined with the place catalogue, as ranking and clustering use it."""

    date: dt.date
    run: ForecastRun
    places: list[PlaceDay]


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
