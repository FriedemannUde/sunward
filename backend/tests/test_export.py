import datetime as dt
import json
from pathlib import Path

from conftest import RUN, make_place, make_weather

from sunward import config
from sunward.export import export
from sunward.models import DayMap, Forecast, IngestSummary
from sunward.store import write_days, write_places

SAT, SUN = dt.date(2026, 12, 12), dt.date(2026, 12, 13)


def store(data_dir: Path, *dates: dt.date) -> None:
    munich = make_place("m", 48.137, 11.575).model_copy(update={"name": config.DEFAULT_ORIGIN})
    write_places(data_dir, [munich, make_place("a", 47.5, 11.0)])
    weather = [
        make_weather(id).model_copy(update={"date": date}) for date in dates for id in ("m", "a")
    ]
    summary = IngestSummary(
        started_at=RUN.fetched_at, finished_at=RUN.fetched_at, places=2, requests={}
    )
    write_days(data_dir, Forecast(run=RUN, weather=weather), summary)


def test_export_covers_every_day_and_drive_time(tmp_path: Path) -> None:
    store(tmp_path / "in", SAT, SUN)
    export(tmp_path / "in", tmp_path / "out")
    data = tmp_path / "out" / "forecast"
    rankings = json.loads((data / "rankings.json").read_text())
    assert {(r["date"], r["max_drive_minutes"]) for r in rankings} == {
        (str(date), hours * 60) for date in (SAT, SUN) for hours in config.MAX_DRIVE_HOURS
    }
    day = DayMap.model_validate_json((data / "days" / f"{SUN}.json").read_bytes())
    assert {p.place.id for p in day.places} == {"m", "a"}
    assert json.loads((data / "travel.json").read_text())["minutes"]["m"] == 0


def test_export_removes_stale_days(tmp_path: Path) -> None:
    store(tmp_path / "in", SAT, SUN)
    export(tmp_path / "in", tmp_path / "out")
    store(tmp_path / "in", SUN)
    export(tmp_path / "in", tmp_path / "out")
    days = tmp_path / "out" / "forecast" / "days"
    assert [p.name for p in days.iterdir()] == [f"{SUN}.json"]
