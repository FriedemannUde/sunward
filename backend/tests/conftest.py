import datetime as dt

import pytest

from sunward.models import (
    DailyWeather,
    Day,
    Forecast,
    ForecastRun,
    HourlyWeather,
    Place,
    PlaceDay,
    PlaceKind,
)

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


def make_hours(place_id: str = "a", date: dt.date = DAY) -> HourlyWeather:
    """A dry, clear day at 3 °C."""
    return HourlyWeather(
        place_id=place_id,
        date=date,
        temperature_c=[3] * 24,
        cloud_cover_pct=[0] * 24,
        precipitation_mm=[0.0] * 24,
        weather_code=[0] * 24,
        is_day=[8 <= h < 16 for h in range(24)],
    )


def make_forecast(place_ids: tuple[str, ...], *dates: dt.date) -> Forecast:
    keys = [(id, date) for date in dates for id in place_ids]
    return Forecast(
        run=RUN,
        weather=[make_weather(id).model_copy(update={"date": date}) for id, date in keys],
        hours=[make_hours(id, date) for id, date in keys],
    )


def make_day(*entries: tuple[Place, DailyWeather]) -> Day:
    return Day(date=DAY, run=RUN, places=[PlaceDay(place=p, weather=w) for p, w in entries])


@pytest.fixture
def weather() -> DailyWeather:
    return make_weather()
