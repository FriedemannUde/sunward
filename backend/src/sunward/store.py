"""Day files as served later from S3 (concept §8): `days/index.json`, `days/{date}/places.json`."""

import datetime as dt
import shutil
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel, ValidationError

from sunward.models import Day, DayIndex, Forecast, Place, PlaceDay

DAYS = "days"
INDEX = "index.json"
PLACES = "places.json"


class NoForecastError(RuntimeError):
    pass


def write_days(data_dir: Path, places: Sequence[Place], forecast: Forecast) -> DayIndex:
    """Replace the stored days with this forecast; the index is written last."""
    by_id = {p.id: p for p in places}
    by_date: dict[dt.date, list[PlaceDay]] = defaultdict(list)
    for w in forecast.weather:
        by_date[w.date].append(PlaceDay(place=by_id[w.place_id], weather=w))

    root = data_dir / DAYS
    for date, entries in sorted(by_date.items()):
        _write(root / date.isoformat() / PLACES, Day(date=date, run=forecast.run, places=entries))
    index = DayIndex(run=forecast.run, dates=sorted(by_date))
    _write(root / INDEX, index)

    current = {d.isoformat() for d in index.dates}
    for stale in root.iterdir():
        if stale.is_dir() and stale.name not in current:
            shutil.rmtree(stale)
    return index


def read_index(data_dir: Path) -> DayIndex:
    return _read(data_dir / DAYS / INDEX, DayIndex)


def read_day(data_dir: Path, date: dt.date) -> Day:
    return _read(data_dir / DAYS / date.isoformat() / PLACES, Day)


def _write(path: Path, model: BaseModel) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(model.model_dump_json(), encoding="utf-8")
    tmp.replace(path)


def _read[M: BaseModel](path: Path, model: type[M]) -> M:
    try:
        return model.model_validate_json(path.read_bytes())
    except FileNotFoundError:
        raise NoForecastError("no forecast stored; run `sunward ingest`") from None
    except ValidationError as e:
        raise NoForecastError(f"{path} is invalid; run `sunward ingest`") from e
