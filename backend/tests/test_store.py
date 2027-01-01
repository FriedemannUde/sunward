import datetime as dt
import json
import subprocess
from pathlib import Path

import pytest
from conftest import RUN, make_forecast, make_place

from sunward.models import Forecast, IngestSummary
from sunward.store import (
    StoreError,
    commit,
    init_ledger,
    pull,
    push,
    read_day,
    read_hours,
    read_index,
    read_places,
    write_days,
    write_places,
)

SAT, SUN = dt.date(2026, 12, 12), dt.date(2026, 12, 13)
SUMMARY = IngestSummary(
    started_at=RUN.fetched_at, finished_at=RUN.fetched_at, places=2, requests={"open-meteo": 2}
)


def forecast(*dates: dt.date) -> Forecast:
    return make_forecast(("b", "a"), *dates)


def test_write_and_read_days(tmp_path: Path) -> None:
    write_places(tmp_path, [make_place("b"), make_place("a")])
    index = write_days(tmp_path, forecast(SAT, SUN), SUMMARY)
    assert index.dates == [SAT, SUN]
    assert read_index(tmp_path) == index
    assert read_index(tmp_path).ingest.requests == {"open-meteo": 2}
    day = read_day(tmp_path, SUN)
    assert day.run == RUN
    assert [(e.place.id, e.weather.date) for e in day.places] == [("a", SUN), ("b", SUN)]


def test_hours_are_read_by_place_in_date_order(tmp_path: Path) -> None:
    write_days(tmp_path, forecast(SUN, SAT), SUMMARY)
    stored = read_hours(tmp_path, [SAT, SUN])
    assert set(stored) == {"a", "b"}
    assert [(h.place_id, h.date) for h in stored["a"]] == [("a", SAT), ("a", SUN)]


def test_files_have_one_row_per_line_sorted_by_id(tmp_path: Path) -> None:
    write_places(tmp_path, [make_place("b"), make_place("a")])
    write_days(tmp_path, forecast(SAT), SUMMARY)
    for name in ("weather.json", "hours.json"):
        lines = (tmp_path / "days" / "2026-12-12" / name).read_text().splitlines()
        rows = [line for line in lines if '"place_id"' in line]
        assert [json.loads(r.rstrip(","))["place_id"] for r in rows] == ["a", "b"]
    places = (tmp_path / "places.json").read_text().splitlines()
    assert sum('"id"' in line for line in places) == 2


def test_new_forecast_removes_stale_days(tmp_path: Path) -> None:
    write_places(tmp_path, [make_place("a"), make_place("b")])
    write_days(tmp_path, forecast(SAT, SUN), SUMMARY)
    write_days(tmp_path, forecast(SUN), SUMMARY)
    assert read_index(tmp_path).dates == [SUN]
    with pytest.raises(StoreError):
        read_day(tmp_path, SAT)


@pytest.mark.parametrize(
    ("read", "remedy"),
    [(read_index, "sunward ingest"), (read_places, "sunward places import")],
)
def test_missing_files_explain_remedy(tmp_path: Path, read: object, remedy: str) -> None:
    with pytest.raises(StoreError, match=remedy):
        read(tmp_path)  # type: ignore[operator]


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout


def test_ledger_commits_to_data_branch(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "--quiet", "-b", "main")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test")
    git(repo, "commit", "--quiet", "--allow-empty", "-m", "main")
    data = repo / "data"

    assert "created branch data" in init_ledger(repo, data)
    assert "already" in init_ledger(repo, data)
    write_places(data, [make_place("a")])
    started = git(data, "rev-parse", "HEAD").strip()
    assert commit(data, "Import places") == started
    assert commit(data, "nothing changed") is None
    assert git(data, "status", "--porcelain") == ""
    assert git(data, "log", "--format=%s").splitlines() == ["Import places"]
    assert git(repo, "log", "--format=%s", "main").splitlines() == ["main"]
    assert (data / "README.md").is_file()

    assert not push(data, started)  # no remote
    origin = tmp_path / "origin.git"
    git(tmp_path, "init", "--quiet", "--bare", str(origin))
    git(repo, "remote", "add", "origin", str(origin))
    assert push(data, started)  # creates the branch
    write_places(data, [make_place("b")])
    replaced = commit(data, "Import more places")
    assert replaced and push(data, replaced)
    assert git(origin, "log", "--format=%s", "data").splitlines() == ["Import more places"]


def clones(tmp_path: Path) -> tuple[Path, Path, Path]:
    """An origin whose `data` branch has a history of two commits, and two clones of it."""
    origin, here, there = tmp_path / "origin.git", tmp_path / "here", tmp_path / "there"
    git(tmp_path, "init", "--quiet", "--bare", "-b", "data", str(origin))
    for clone in (here, there):
        git(tmp_path, "clone", "--quiet", str(origin), str(clone))
        git(clone, "config", "user.email", "test@example.com")
        git(clone, "config", "user.name", "Test")
    for id in ("old", "a"):
        write_places(there, [make_place(id)])
        git(there, "add", "--all")
        git(there, "commit", "--quiet", "-m", id)
    git(there, "push", "--quiet", "origin", "data")
    assert pull(here)
    return origin, here, there


def record(data: Path, place_id: str) -> None:
    write_places(data, [make_place(place_id)])
    replaced = commit(data, place_id)
    assert replaced
    push(data, replaced)


def test_a_change_leaves_no_history_on_origin(tmp_path: Path) -> None:
    origin, here, there = clones(tmp_path)
    assert git(origin, "log", "--format=%s", "data").splitlines() == ["a", "old"]
    record(here, "b")
    assert git(origin, "log", "--format=%s", "data").splitlines() == ["b"]
    assert pull(there)  # from the old history onto the new commit
    assert [p.id for p in read_places(there)] == ["b"]


def test_push_never_replaces_a_change_from_elsewhere(tmp_path: Path) -> None:
    origin, here, there = clones(tmp_path)
    record(here, "b")
    git(there, "fetch", "--quiet", "origin")  # knowing the change is not having taken it over
    with pytest.raises(StoreError, match="push"):
        record(there, "c")
    assert git(origin, "log", "--format=%s", "data").splitlines() == ["b"]
    assert pull(there)
    record(there, "d")
    assert git(origin, "log", "--format=%s", "data").splitlines() == ["d"]


def test_commit_without_ledger_is_a_no_op(tmp_path: Path) -> None:
    write_places(tmp_path, [make_place("a")])
    assert commit(tmp_path, "x") is None
