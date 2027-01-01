"""The data ledger: JSON files in the `data` branch worktree.

Layout:

    places.json                 place catalogue
    days/index.json             dates, model run, ingest summary
    days/{date}/weather.json    daily values per place
    days/{date}/hours.json      hourly values per place

Lists are written one element per line, sorted by id, so a diff of two states
shows exactly which places changed. The branch is a single commit: every change
replaces it, so past forecasts do not pile up.
"""

import datetime as dt
import json
import shutil
import subprocess
from collections import defaultdict
from collections.abc import Sequence
from importlib.resources import files
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from sunward.models import (
    DailyWeather,
    Day,
    DayHours,
    DayIndex,
    DayWeather,
    Forecast,
    HourlyWeather,
    IngestSummary,
    Place,
    PlaceDay,
)

PLACES = "places.json"
DAYS = "days"
INDEX = "index.json"
WEATHER = "weather.json"
HOURS = "hours.json"
BRANCH = "data"


class StoreError(RuntimeError):
    pass


class _Catalogue(BaseModel):
    places: list[Place]


# Places


def write_places(data_dir: Path, places: Sequence[Place]) -> Path:
    path = data_dir / PLACES
    _write(path, _Catalogue(places=sorted(places, key=lambda p: p.id)), "places")
    return path


def read_places(data_dir: Path) -> tuple[Place, ...]:
    places = _read(data_dir / PLACES, _Catalogue, "run `sunward places import`").places
    if len({p.id for p in places}) != len(places):
        raise StoreError("place catalogue contains duplicate ids")
    return tuple(places)


# Days


def write_days(data_dir: Path, forecast: Forecast, summary: IngestSummary) -> DayIndex:
    """Replace the stored days with this forecast; the index is written last."""
    by_date: dict[dt.date, list[DailyWeather]] = defaultdict(list)
    for w in forecast.weather:
        by_date[w.date].append(w)
    hours_by_date: dict[dt.date, list[HourlyWeather]] = defaultdict(list)
    for h in forecast.hours:
        hours_by_date[h.date].append(h)

    root = data_dir / DAYS
    for date, rows in sorted(by_date.items()):
        rows.sort(key=lambda w: w.place_id)
        day = DayWeather(date=date, run=forecast.run, weather=rows)
        _write(root / date.isoformat() / WEATHER, day, "weather")
        hours = sorted(hours_by_date[date], key=lambda h: h.place_id)
        day_hours = DayHours(date=date, run=forecast.run, hours=hours)
        _write(root / date.isoformat() / HOURS, day_hours, "hours")
    index = DayIndex(run=forecast.run, dates=sorted(by_date), ingest=summary)
    _write(root / INDEX, index)

    current = {d.isoformat() for d in index.dates}
    for stale in root.iterdir():
        if stale.is_dir() and stale.name not in current:
            shutil.rmtree(stale)
    return index


def read_index(data_dir: Path) -> DayIndex:
    return _read(data_dir / DAYS / INDEX, DayIndex, "run `sunward ingest`")


def read_day(data_dir: Path, date: dt.date) -> Day:
    """The stored values of one date joined with the catalogue."""
    stored = _read(data_dir / DAYS / date.isoformat() / WEATHER, DayWeather, "run `sunward ingest`")
    by_id = {p.id: p for p in read_places(data_dir)}
    entries = [
        PlaceDay(place=by_id[w.place_id], weather=w) for w in stored.weather if w.place_id in by_id
    ]
    return Day(date=stored.date, run=stored.run, places=entries)


def read_hours(data_dir: Path, dates: Sequence[dt.date]) -> dict[str, list[HourlyWeather]]:
    """The stored hours of these dates by place id, in the order of the dates."""
    by_place: dict[str, list[HourlyWeather]] = defaultdict(list)
    for date in dates:
        path = data_dir / DAYS / date.isoformat() / HOURS
        for h in _read(path, DayHours, "run `sunward ingest`").hours:
            by_place[h.place_id].append(h)
    return dict(by_place)


# Git ledger


def init_ledger(repo: Path, data_dir: Path) -> str:
    """Check out the `data` branch as a worktree at `data_dir`; create it if needed."""
    if (data_dir / ".git").exists():
        return f"{data_dir} is already a worktree"
    if _git(repo, "branch", "--list", BRANCH).strip():
        _git(repo, "worktree", "add", str(data_dir), BRANCH)
        return f"checked out existing branch {BRANCH} at {data_dir}"
    if _git(repo, "branch", "--remotes", "--list", f"origin/{BRANCH}").strip():
        _git(repo, "worktree", "add", "--track", "-b", BRANCH, str(data_dir), f"origin/{BRANCH}")
        return f"checked out origin/{BRANCH} at {data_dir}"
    _git(repo, "worktree", "add", "--orphan", "-b", BRANCH, str(data_dir))
    readme = files("sunward").joinpath("data/ledger-readme.md").read_text(encoding="utf-8")
    (data_dir / "README.md").write_text(readme, encoding="utf-8")
    _git(data_dir, "add", "--all")
    _git(data_dir, "commit", "--quiet", "-m", "Start data ledger")
    return f"created branch {BRANCH} at {data_dir}"


def commit(data_dir: Path, message: str) -> str | None:
    """Make the current files the ledger's only commit.

    Returns the commit it replaces, for `push`; None if nothing changed or without a ledger.
    """
    if not (data_dir / ".git").exists():
        return None
    _git(data_dir, "add", "--all")
    if not _git(data_dir, "status", "--porcelain").strip():
        return None
    replaced = _git(data_dir, "rev-parse", "HEAD").strip()
    tree = _git(data_dir, "write-tree").strip()
    snapshot = _git(data_dir, "commit-tree", tree, "-m", message).strip()
    _git(data_dir, "reset", "--quiet", "--soft", snapshot)
    return replaced


def pull(data_dir: Path) -> bool:
    """Take over the state on `origin`, dropping any other local one; False if no remote."""
    if not _has_origin(data_dir):
        return False
    _git(data_dir, "fetch", "--quiet", "origin", BRANCH)
    _git(data_dir, "reset", "--quiet", "--hard", "FETCH_HEAD")
    return True


def push(data_dir: Path, replaced: str) -> bool:
    """Publish the ledger's commit in place of `replaced`; False if no remote.

    Fails if `origin` holds any other commit, so a change made elsewhere is never lost.
    """
    if not _has_origin(data_dir):
        return False
    published = _git(data_dir, "branch", "--remotes", "--list", f"origin/{BRANCH}").strip()
    ref = f"refs/heads/{BRANCH}"
    expected = replaced if published else ""  # empty: the branch must not exist yet
    _git(
        data_dir, "push", "--quiet", f"--force-with-lease={ref}:{expected}", "origin", f"HEAD:{ref}"
    )
    return True


def _has_origin(data_dir: Path) -> bool:
    return (data_dir / ".git").exists() and "origin" in _git(data_dir, "remote").split()


def _git(cwd: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise StoreError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


# Files


def _write(path: Path, model: BaseModel, rows_field: str | None = None) -> None:
    """Pretty enough to diff: header fields one per line, `rows_field` one element per line."""
    data: dict[str, Any] = model.model_dump(mode="json")
    rows = data.pop(rows_field) if rows_field else None
    lines = [f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in data.items()]
    if rows is not None:
        body = ",\n".join(f"    {json.dumps(r, ensure_ascii=False)}" for r in rows)
        lines.append(f"  {json.dumps(rows_field)}: [\n{body}\n  ]")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="utf-8")
    tmp.replace(path)


def _read[M: BaseModel](path: Path, model: type[M], remedy: str) -> M:
    try:
        return model.model_validate_json(path.read_bytes())
    except FileNotFoundError:
        raise StoreError(f"{path} not found; {remedy}") from None
    except ValidationError as e:
        raise StoreError(f"{path} is invalid; {remedy}") from e
