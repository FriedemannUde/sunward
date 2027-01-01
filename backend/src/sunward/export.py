"""Static export: the API's answers for the default origin as files, so no server is needed.

forecast/text.json, origin.json, days.json    as /v1/text, /v1/origin, /v1/days
forecast/travel.json                          as /v1/travel
forecast/days/{date}.json                     as /v1/days/{date}
forecast/hours/{place_id}.json                as /v1/places/{place_id}/hours
forecast/rankings.json                        every date and offered drive time in one list
"""

from pathlib import Path

from pydantic import BaseModel, TypeAdapter

from sunward import config, strings, travel
from sunward.hourly import place_hours
from sunward.models import DayRanking
from sunward.places import resolve_origin
from sunward.ranking import map_day, rank_day
from sunward.store import read_day, read_hours, read_index, read_places

_RANKINGS = TypeAdapter(list[DayRanking])


def export(data_dir: Path, out_dir: Path) -> list[Path]:
    """Write all files and remove those outside the forecast; the day index is written last."""
    places = read_places(data_dir)
    index = read_index(data_dir)
    origin = resolve_origin(places, config.DEFAULT_ORIGIN)
    root = out_dir / "forecast"
    written: list[Path] = []

    def write(name: str, content: bytes) -> None:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(content)
        tmp.replace(path)
        written.append(path)

    def write_model(name: str, model: BaseModel) -> None:
        write(name, model.model_dump_json().encode())

    rankings: list[DayRanking] = []
    for date in index.dates:
        day = read_day(data_dir, date)
        write_model(f"days/{date.isoformat()}.json", map_day(day))
        rankings += [
            rank_day(day, origin, hours * 60, config.RANKING_LIMIT)
            for hours in config.MAX_DRIVE_HOURS
        ]
    for place_id, days in read_hours(data_dir, index.dates).items():
        write_model(f"hours/{place_id}.json", place_hours(place_id, index.run, days))
    write("rankings.json", _RANKINGS.dump_json(rankings))
    write_model("travel.json", travel.estimate_all(origin, places))
    write_model("origin.json", origin)
    write_model("text.json", strings.WEB)
    write_model("days.json", index)

    for path in {*root.glob("days/*.json"), *root.glob("hours/*.json")} - set(written):
        path.unlink()
    return written
