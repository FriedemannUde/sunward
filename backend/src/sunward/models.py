"""Domain model. Single source of truth for the API contract."""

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


# Stored precision: what a day decision needs, no more.
Whole = Annotated[int, BeforeValidator(_rounded(0))]
Tenth = Annotated[float, BeforeValidator(_rounded(1))]
Coordinate = Annotated[float, BeforeValidator(_rounded(4))]  # ~11 m

HOURS_PER_DAY = 24  # also on clock changes: a forecast has one UTC offset throughout
type Hours[T] = Annotated[list[T], Field(min_length=HOURS_PER_DAY, max_length=HOURS_PER_DAY)]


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
    """Provenance of a forecast. `best_match` blends models; the run is a reference model's."""

    model: str
    reference_model: str
    reference_run: dt.datetime
    fetched_at: dt.datetime


class DailyWeather(Frozen):
    place_id: str
    date: dt.date
    sunshine_h: Tenth = Field(ge=0, le=24)
    daylight_h: Tenth = Field(ge=0, le=24)  # legend and share denominator
    tmax_c: Whole
    tmin_c: Whole
    precipitation_mm: Tenth = Field(ge=0)  # the wet threshold is 1 mm
    precipitation_h: Whole = Field(ge=0, le=24)
    gust_max_kmh: Whole = Field(ge=0)


class HourlyWeather(Frozen):
    """One place and date; each list holds the hours 0 to 23.

    Temperature and clouds apply at the full hour, precipitation to the hour before it.
    """

    place_id: str
    date: dt.date
    temperature_c: Hours[Whole]
    cloud_cover_pct: Hours[Annotated[Whole, Field(ge=0, le=100)]]
    precipitation_mm: Hours[Annotated[Tenth, Field(ge=0)]]
    weather_code: Hours[Annotated[int, Field(ge=0, le=99)]]  # WMO 4677
    is_day: Hours[bool]


class Forecast(Frozen):
    """`weather` and `hours` cover the same places and dates."""

    run: ForecastRun
    weather: list[DailyWeather]
    hours: list[HourlyWeather]


class DayWeather(Frozen):
    """`days/{date}/weather.json`: daily values of all places for one date."""

    date: dt.date
    run: ForecastRun
    weather: list[DailyWeather]


class DayHours(Frozen):
    """`days/{date}/hours.json`: hourly values of all places for one date."""

    date: dt.date
    run: ForecastRun
    hours: list[HourlyWeather]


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


class TravelTimes(Frozen):
    """Drive times from one origin to every place, independent of the day."""

    origin_id: str
    source: Literal["estimate", "routing"]
    minutes: dict[str, int]  # by place id


class NoteKind(StrEnum):
    WET = "wet"
    GUSTY = "gusty"
    SUNNY = "sunny"
    DULL = "dull"
    MIXED = "mixed"


class Note(Frozen):
    kind: NoteKind
    value: float | None = None


class RatedPlace(Frozen):
    """A place's daily values with everything derived from them."""

    place: Place
    weather: DailyWeather
    sun_share: float = Field(ge=0, le=1)
    note: Note


class Sky(StrEnum):
    CLEAR = "clear"
    PARTLY_CLOUDY = "partly_cloudy"
    CLOUDY = "cloudy"
    FOG = "fog"
    RAIN = "rain"
    SNOW = "snow"
    THUNDERSTORM = "thunderstorm"


class Hour(Frozen):
    temperature_c: Whole
    cloud_cover_pct: Whole
    precipitation_mm: Tenth  # of the hour before
    sky: Sky
    is_day: bool


class PlaceHours(Frozen):
    """The hours 0 to 23 of every forecast date for one place."""

    place_id: str
    run: ForecastRun
    days: dict[dt.date, list[Hour]]


class RankedPlace(RatedPlace):
    travel: TravelTime


class DayRanking(Frozen):
    date: dt.date
    run: ForecastRun
    origin: Origin
    max_drive_minutes: int
    places: list[RankedPlace]


class DayMap(Frozen):
    """All places of one date, rated, as the map shows them."""

    date: dt.date
    run: ForecastRun
    daylight_h: Tenth  # median over places: the legend's possible sunshine
    places: list[RatedPlace]


class UiText(Frozen):
    """German user-facing text of the web app and the drive times it offers.

    `{name}` marks a value to fill in.
    """

    locale: str
    app_title: str
    origin: str
    origin_placeholder: str
    unknown_origin: str
    max_drive: str
    max_drive_hours: list[int]
    hours: str
    day_title: str
    sunshine: str
    sunshine_of: str
    tmax: str
    precipitation: str
    precipitation_none: str
    gusts: str
    elevation: str
    drive: str
    ranking_title: str
    ranking_columns: str
    no_places: str
    best_within_reach: str
    legend: str
    cluster_places: str
    cluster_sunshine: str
    cluster_tmax: str
    cluster_zoom: str
    travel_estimate: str
    source: str
    attribution: str
    notes: dict[NoteKind, str]
    hours_title: str
    hours_explained: str
    hour: str
    sky: dict[Sky, str]
