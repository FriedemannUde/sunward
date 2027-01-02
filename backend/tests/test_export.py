import datetime as dt
from pathlib import Path

from conftest import RUN, make_forecast, make_place

from sunward.export import export
from sunward.models import DayMap, ForecastDays, IngestSummary, PlaceHours
from sunward.store import write_days, write_places

SAT, SUN = dt.date(2026, 12, 12), dt.date(2026, 12, 13)


def store(data_dir: Path, *dates: dt.date) -> None:
    write_places(data_dir, [make_place("m", 48.137, 11.575), make_place("a", 47.5, 11.0)])
    summary = IngestSummary(
        started_at=RUN.fetched_at, finished_at=RUN.fetched_at, places=2, requests={}
    )
    write_days(data_dir, make_forecast(("m", "a"), *dates), summary)


def test_export_covers_every_day_and_place(tmp_path: Path) -> None:
    store(tmp_path / "in", SAT, SUN)
    export(tmp_path / "in", tmp_path / "out")
    data = tmp_path / "out" / "forecast"
    days = ForecastDays.model_validate_json((data / "days.json").read_bytes())
    assert [d.date for d in days.days] == [SAT, SUN]
    day = DayMap.model_validate_json((data / "days" / f"{SUN}.json").read_bytes())
    assert {p.place.id for p in day.places} == {"m", "a"}
    for id in ("m", "a"):
        hours = PlaceHours.model_validate_json((data / "hours" / f"{id}.json").read_bytes())
        assert (hours.place_id, list(hours.days)) == (id, [SAT, SUN])


def test_export_removes_stale_days_and_places(tmp_path: Path) -> None:
    store(tmp_path / "in", SAT, SUN)
    export(tmp_path / "in", tmp_path / "out")
    stale = tmp_path / "out" / "forecast" / "hours" / "gone.json"
    stale.write_text("{}")
    store(tmp_path / "in", SUN)
    export(tmp_path / "in", tmp_path / "out")
    days = tmp_path / "out" / "forecast" / "days"
    assert [p.name for p in days.iterdir()] == [f"{SUN}.json"]
    assert not stale.exists()
