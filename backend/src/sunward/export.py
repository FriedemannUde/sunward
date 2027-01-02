"""Static export: every answer of the API as a file, so no server is needed.

forecast/text.json, days.json     as /v1/text, /v1/days
forecast/days/{date}.json         as /v1/days/{date}
forecast/hours/{place_id}.json    as /v1/places/{place_id}/hours
"""

from pathlib import Path

from pydantic import BaseModel

from sunward import strings
from sunward.daily import map_day, summarize
from sunward.hourly import place_hours
from sunward.store import read_day, read_hours, read_index


def export(data_dir: Path, out_dir: Path) -> list[Path]:
    """Write all files and remove all others; the list of days is written last."""
    index = read_index(data_dir)
    root = out_dir / "forecast"
    written: list[Path] = []

    def write(name: str, model: BaseModel) -> None:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(model.model_dump_json().encode())
        tmp.replace(path)
        written.append(path)

    days = [read_day(data_dir, date) for date in index.dates]
    for day in days:
        write(f"days/{day.date.isoformat()}.json", map_day(day))
    for place_id, hours in read_hours(data_dir, index.dates).items():
        write(f"hours/{place_id}.json", place_hours(place_id, index.run, hours))
    write("text.json", strings.WEB)
    write("days.json", summarize(index, days))

    for path in set(root.rglob("*.json")) - set(written):
        path.unlink()
    return written
