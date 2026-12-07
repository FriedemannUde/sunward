import datetime as dt
from pathlib import Path

import pytest
from conftest import RUN, make_place, make_weather

from sunward.models import Forecast
from sunward.store import NoForecastError, read_day, read_index, write_days

SAT, SUN = dt.date(2026, 12, 12), dt.date(2026, 12, 13)


def forecast(*dates: dt.date) -> Forecast:
    weather = [
        make_weather(pid).model_copy(update={"date": d}) for d in dates for pid in ("a", "b")
    ]
    return Forecast(run=RUN, weather=weather)


def test_write_and_read_days(tmp_path: Path) -> None:
    places = [make_place("a"), make_place("b")]
    index = write_days(tmp_path, places, forecast(SAT, SUN))
    assert index.dates == [SAT, SUN]
    assert read_index(tmp_path) == index
    day = read_day(tmp_path, SUN)
    assert day.run == RUN
    assert [(e.place.id, e.weather.date) for e in day.places] == [("a", SUN), ("b", SUN)]
    assert (tmp_path / "days" / "2026-12-13" / "places.json").is_file()


def test_new_forecast_removes_stale_days(tmp_path: Path) -> None:
    places = [make_place("a"), make_place("b")]
    write_days(tmp_path, places, forecast(SAT, SUN))
    write_days(tmp_path, places, forecast(SUN))
    assert read_index(tmp_path).dates == [SUN]
    with pytest.raises(NoForecastError):
        read_day(tmp_path, SAT)


def test_missing_forecast_explains_ingest(tmp_path: Path) -> None:
    with pytest.raises(NoForecastError, match="sunward ingest"):
        read_index(tmp_path)
