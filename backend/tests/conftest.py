import datetime as dt

import pytest

from sunward.models import DailyWeather, Day, ForecastRun, Place, PlaceDay, PlaceKind

RUN = ForecastRun(
    model="best_match",
    reference_model="dwd_icon_d2",
    reference_run=dt.datetime(2026, 12, 7, 6, tzinfo=dt.UTC),
    fetched_at=dt.datetime(2026, 12, 7, 9, tzinfo=dt.UTC),
)
DAY = dt.date(2026, 12, 12)


def make_place(id: str, lat: float = 47.5, lon: float = 11.0) -> Place:
    return Place(id=id, name=id.title(), lat=lat, lon=lon, kind=PlaceKind.TOWN, source_id=f"t:{id}")


def make_weather(place_id: str = "a", /, **values: float) -> DailyWeather:
    defaults: dict[str, float] = {
        "sunshine_h": 4.0,
        "daylight_h": 8.5,
        "tmax_c": 3.0,
        "tmin_c": -4.0,
        "precipitation_mm": 0.0,
        "precipitation_h": 0.0,
        "gust_max_kmh": 20.0,
    }
    return DailyWeather.model_validate({"place_id": place_id, "date": DAY, **defaults, **values})


def make_day(*entries: tuple[Place, DailyWeather]) -> Day:
    return Day(date=DAY, run=RUN, places=[PlaceDay(place=p, weather=w) for p, w in entries])


@pytest.fixture
def weather() -> DailyWeather:
    return make_weather()
