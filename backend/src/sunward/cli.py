"""Command line interface: the interface for humans and local agents."""

import csv
import datetime as dt
import json
import logging
import re
import sys
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated
from zoneinfo import ZoneInfo

import typer

from sunward import config, http, strings
from sunward.cache import JsonCache
from sunward.export import export
from sunward.hourly import place_hours
from sunward.models import DayIndex, DayRanking, Hour, IngestSummary, Place, PlaceKind
from sunward.places import curated_places, find_place, resolve_origin
from sunward.ranking import rank_day
from sunward.sources import geonames
from sunward.sources.openmeteo import OpenMeteoClient, OpenMeteoConfig, OpenMeteoError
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

log = logging.getLogger(__name__)

app = typer.Typer(no_args_is_help=True, help="Find sunny places within reach.")
places_app = typer.Typer(no_args_is_help=True, help="Manage the place catalogue.")
data_app = typer.Typer(no_args_is_help=True, help="Manage the git data ledger.")
app.add_typer(places_app, name="places")
app.add_typer(data_app, name="data")

_DAY_ALIASES = {"heute": 0, "today": 0, "morgen": 1, "tomorrow": 1}
_WEEKDAYS = ("mo", "di", "mi", "do", "fr", "sa", "so")
_DURATION = re.compile(r"^(?:(\d+)h)?(?:(\d+)m(?:in)?)?$")


def parse_day(value: str, today: dt.date) -> dt.date:
    """heute/morgen, a German weekday abbreviation (next occurrence, today included) or ISO."""
    key = value.strip().casefold()
    if key in _DAY_ALIASES:
        return today + dt.timedelta(days=_DAY_ALIASES[key])
    if key in _WEEKDAYS:
        return today + dt.timedelta(days=(_WEEKDAYS.index(key) - today.weekday()) % 7)
    try:
        return dt.date.fromisoformat(key)
    except ValueError:
        raise typer.BadParameter("use heute, morgen, mo..so or YYYY-MM-DD") from None


def parse_duration(value: str) -> int:
    """Minutes from "2h", "90m", "1h30m" or "1:30"."""
    key = value.strip().casefold()
    if ":" in key:
        hours, _, minutes = key.partition(":")
        if hours.isdigit() and minutes.isdigit():
            return int(hours) * 60 + int(minutes)
    elif (match := _DURATION.match(key)) and any(match.groups()):
        return int(match[1] or 0) * 60 + int(match[2] or 0)
    raise typer.BadParameter("use for example 2h, 90m, 1h30m or 1:30")


def _fail(message: str) -> typer.Exit:
    typer.echo(message, err=True)
    return typer.Exit(1)


def _update(data_dir: Path) -> None:
    """Start from the ledger's latest state, so the push at the end fast-forwards."""
    try:
        pull(data_dir)
    except StoreError as e:
        log.warning("continuing with the local ledger: %s", e)


def _record(data_dir: Path, message: str) -> str:
    """Commit and push the ledger; the status suffix for the command's output line."""
    committed = commit(data_dir, message)
    try:
        pushed = push(data_dir)
    except StoreError as e:
        status = "committed locally" if committed else "nothing new"
        raise _fail(f"{status}; push failed, run `git -C data push`: {e}") from None
    done = [word for word, flag in (("committed", committed), ("pushed", pushed)) if flag]
    return f" ({', '.join(done)})" if done else ""


@app.callback()
def main(
    quiet: Annotated[bool, typer.Option("--quiet", "-q", help="Warnings only")] = False,
) -> None:
    """Progress goes to stderr, results to stdout. Requests are logged to logs/audit.jsonl."""
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    logging.getLogger("sunward").setLevel(logging.WARNING if quiet else logging.INFO)


@data_app.command("init")
def init_data() -> None:
    """Check out (or create) the `data` branch as a worktree at data/."""
    try:
        typer.echo(init_ledger(config.repo_root(), config.data_dir()))
    except (StoreError, config.ConfigError) as e:
        raise _fail(str(e)) from None


@data_app.command("pull")
def pull_data() -> None:
    """Fetch the latest stored forecast from the `data` branch."""
    try:
        data_dir = config.data_dir()
        pulled = pull(data_dir)
    except (StoreError, config.ConfigError) as e:
        raise _fail(str(e)) from None
    if not pulled:
        raise _fail(f"{data_dir} has no remote; run `sunward data init`")
    typer.echo(f"{data_dir} is up to date")


@places_app.command("import")
def import_places(
    min_population: Annotated[
        int, typer.Option(min=0, help="Minimum population of a town")
    ] = config.MIN_POPULATION,
) -> None:
    """Import towns in the region from GeoNames, add curated places, commit and push the ledger."""
    try:
        with http.client("geonames", config.audit_log()) as client:
            towns = geonames.import_places(
                client, config.cache_dir(), config.REGION, min_population
            )
    except geonames.GeoNamesError as e:
        raise _fail(f"GeoNames import failed: {e}") from None
    places = [*towns, *curated_places()]
    data_dir = config.data_dir()
    _update(data_dir)
    path = write_places(data_dir, places)
    countries = Counter(p.country_code for p in places)
    summary = ", ".join(f"{c} {n}" for c, n in sorted(countries.items(), key=lambda i: str(i[0])))
    status = _record(data_dir, f"Import places: {len(places)} ({summary})")
    typer.echo(f"{len(places)} places ({summary}) -> {path}{status}")


@places_app.command("candidates")
def place_candidates(
    kind: Annotated[
        PlaceKind, typer.Option(help="peak: GeoNames peaks and mountains; town: any size")
    ] = PlaceKind.PEAK,
    min_elevation: Annotated[int, typer.Option(min=0, help="Minimum elevation in m")] = 1000,
) -> None:
    """List places in the region the catalogue could add, as CSV, highest first."""
    if kind is PlaceKind.STATION:
        raise _fail("candidates exist for peak and town")
    try:
        with http.client("geonames", config.audit_log()) as client:
            found = geonames.find_candidates(
                client, config.cache_dir(), config.REGION, kind, min_elevation
            )
    except geonames.GeoNamesError as e:
        raise _fail(f"GeoNames download failed: {e}") from None
    catalogue = _places()
    ids, names = {p.id for p in catalogue}, {p.name for p in catalogue}
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        ["name", "elevation_m", "population", "country", "lat", "lon", "in_catalogue", "geonames"]
    )
    for p in found:
        gid = p.source_id.removeprefix("geonames:")
        out.writerow(
            [
                p.name,
                p.elevation_m,
                p.population if p.population is not None else "",
                p.country_code or "",
                p.lat,
                p.lon,
                "yes" if p.id in ids or p.name in names else "",
                f"https://www.geonames.org/{gid}",
            ]
        )
    typer.echo(f"{len(found)} {kind} candidates at or above {min_elevation} m", err=True)


@app.command()
def ingest() -> None:
    """Fetch the forecast for all places, write the day files, commit and push the ledger."""
    data_dir = config.data_dir()
    _update(data_dir)
    places = _places()
    started_at = dt.datetime.now(dt.UTC)
    requests: Counter[str] = Counter()
    try:
        with http.client("open-meteo", config.audit_log(), requests) as client:
            om = OpenMeteoClient(client, JsonCache(config.cache_dir()), OpenMeteoConfig())
            forecast = om.forecast(places)
    except OpenMeteoError as e:
        raise _fail(f"Open-Meteo request failed: {e}") from None
    summary = IngestSummary(
        started_at=started_at,
        finished_at=dt.datetime.now(dt.UTC),
        places=len(places),
        requests=dict(requests),
    )
    index = write_days(data_dir, forecast, summary)
    span = f"{index.dates[0]}..{index.dates[-1]}" if index.dates else "no dates"
    run = forecast.run.reference_run.strftime("%Y-%m-%d %H UTC")
    status = _record(
        data_dir,
        f"Ingest {span}: reference run {run}, {len(places)} places, requests {summary.requests}",
    )
    typer.echo(
        f"{len(forecast.weather)} daily values for {len(places)} places, {span}, "
        f"requests {summary.requests}{status}"
    )


@app.command()
def day(
    day: Annotated[str, typer.Argument(help="heute, morgen, mo..so or YYYY-MM-DD")],
    origin: Annotated[
        str, typer.Option("--from", help="Place name or lat,lon")
    ] = config.DEFAULT_ORIGIN,
    max_drive: Annotated[str, typer.Option(help="Maximum drive time, e.g. 2h")] = "2h",
    limit: Annotated[int, typer.Option(min=1, help="Number of places to show")] = 15,
    as_json: Annotated[bool, typer.Option("--json", help="Machine-readable output")] = False,
) -> None:
    """Rank places by sunshine for one day from the stored forecast."""
    tz = ZoneInfo(OpenMeteoConfig.timezone)
    date = parse_day(day, dt.datetime.now(tz).date())
    max_minutes = parse_duration(max_drive)
    try:
        start = resolve_origin(_places(), origin)
    except LookupError as e:
        raise typer.BadParameter(str(e), param_hint="--from") from None

    try:
        _index_with(date)
        stored = read_day(config.data_dir(), date)
    except StoreError as e:
        raise _fail(str(e)) from None

    ranking = rank_day(stored, start, max_minutes, limit)
    if as_json:
        typer.echo(ranking.model_dump_json(indent=2))
    else:
        typer.echo(render(ranking, tz))


@app.command()
def hours(
    place: Annotated[str, typer.Argument(help="Place name or id")],
    day: Annotated[str, typer.Argument(help="heute, morgen, mo..so or YYYY-MM-DD")],
    as_json: Annotated[bool, typer.Option("--json", help="Machine-readable output")] = False,
) -> None:
    """Show the hours of one place and day from the stored forecast."""
    tz = ZoneInfo(OpenMeteoConfig.timezone)
    date = parse_day(day, dt.datetime.now(tz).date())
    if (found := find_place(_places(), place)) is None:
        raise typer.BadParameter(f"unknown place: {place!r}", param_hint="PLACE")
    try:
        index = _index_with(date)
        stored = read_hours(config.data_dir(), [date]).get(found.id)
    except StoreError as e:
        raise _fail(str(e)) from None
    if stored is None:
        raise _fail(f"no forecast for {found.name} on {date}")
    result = place_hours(found.id, index.run, stored)
    if as_json:
        typer.echo(result.model_dump_json(indent=2))
    else:
        title = strings.hours_title(found.name, date)
        source = strings.source(index.run, tz)
        typer.echo("\n".join([title, "", *render_hours(result.days[date]), "", source]))


@app.command("export")
def export_files() -> None:
    """Write the stored forecast as static files for the web app, from the default origin."""
    try:
        out_dir = config.export_dir()
        written = export(config.data_dir(), out_dir)
    except (StoreError, config.ConfigError) as e:
        raise _fail(str(e)) from None
    except LookupError as e:
        raise _fail(f"default origin: {e}") from None
    typer.echo(f"{len(written)} files -> {out_dir}")


@app.command()
def serve(
    port: Annotated[int, typer.Option(min=1, max=65535, help="Local port")] = 8000,
) -> None:
    """Serve the API on localhost for the web app."""
    import uvicorn

    uvicorn.run("sunward.api:app", host="127.0.0.1", port=port)


@app.command()
def openapi() -> None:
    """Print the API's OpenAPI schema, the source of the web app's TypeScript types."""
    from sunward.api import app as api

    typer.echo(json.dumps(api.openapi(), indent=2, ensure_ascii=False))


def _index_with(date: dt.date) -> DayIndex:
    index = read_index(config.data_dir())
    if date not in index.dates:
        span = f"{index.dates[0]}..{index.dates[-1]}" if index.dates else "none"
        raise typer.BadParameter(f"{date} is outside the forecast ({span})", param_hint="DAY")
    return index


def _places() -> tuple[Place, ...]:
    try:
        return read_places(config.data_dir())
    except (StoreError, config.ConfigError) as e:
        raise _fail(str(e)) from None


def render(ranking: DayRanking, tz: dt.tzinfo) -> str:
    lines = [strings.day_title(ranking.date, ranking.origin.name, ranking.max_drive_minutes), ""]
    if not ranking.places:
        return "\n".join([*lines, strings.NO_PLACES])
    rows = [
        (
            str(i),
            r.place.name,
            f"{strings.number(r.weather.sunshine_h)} h",
            f"{round(r.sun_share * 100)} %",
            f"{r.weather.tmax_c}°",
            strings.note(r.note),
            f"~{strings.duration(r.travel.minutes)}",
        )
        for i, r in enumerate(ranking.places, 1)
    ]
    lines += _table([strings.COLUMNS, *rows], left={1, 5})
    lines += ["", strings.TRAVEL_ESTIMATE, strings.source(ranking.run, tz)]
    return "\n".join(lines)


def render_hours(hours: Sequence[Hour]) -> list[str]:
    rows = [
        (
            f"{i:02d}",
            strings.SKY[h.sky],
            f"{h.temperature_c}°",
            f"{strings.number(h.precipitation_mm)} mm",
            f"{h.cloud_cover_pct} %",
        )
        for i, h in enumerate(hours)
    ]
    return [*_table([strings.HOUR_COLUMNS, *rows], left={1}), "", strings.HOURS_EXPLAINED]


def _table(rows: Sequence[Sequence[str]], left: set[int]) -> list[str]:
    """Aligned columns, right-aligned except those in `left`."""
    widths = [max(map(len, column)) for column in zip(*rows, strict=True)]
    return [
        "  ".join(
            v.ljust(w) if c in left else v.rjust(w)
            for c, (v, w) in enumerate(zip(row, widths, strict=True))
        ).rstrip()
        for row in rows
    ]
