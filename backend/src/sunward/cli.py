"""Command line interface: the interface for humans and local agents (decision 0003)."""

import datetime as dt
import logging
import re
from typing import Annotated
from zoneinfo import ZoneInfo

import httpx
import typer

from sunward import strings
from sunward.cache import JsonCache, default_cache_dir
from sunward.models import DayRanking
from sunward.places import resolve_origin, seed_places
from sunward.ranking import rank_day
from sunward.sources.openmeteo import OpenMeteoClient, OpenMeteoConfig, OpenMeteoError

app = typer.Typer(no_args_is_help=True, help="Find sunny places within reach.")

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


@app.callback()
def main(verbose: Annotated[bool, typer.Option("--verbose", "-v")] = False) -> None:
    logging.basicConfig(level=logging.INFO if verbose else logging.WARNING, format="%(message)s")


@app.command()
def day(
    day: Annotated[str, typer.Argument(help="heute, morgen, mo..so or YYYY-MM-DD")],
    origin: Annotated[str, typer.Option("--from", help="Place name or lat,lon")] = "München",
    max_drive: Annotated[str, typer.Option(help="Maximum drive time, e.g. 2h")] = "2h",
    limit: Annotated[int, typer.Option(min=1, help="Number of places to show")] = 15,
    as_json: Annotated[bool, typer.Option("--json", help="Machine-readable output")] = False,
) -> None:
    """Rank places by sunshine for one day within a drive-time limit."""
    config = OpenMeteoConfig()
    tz = ZoneInfo(config.timezone)
    date = parse_day(day, dt.datetime.now(tz).date())
    max_minutes = parse_duration(max_drive)
    places = seed_places()
    try:
        start = resolve_origin(places, origin)
    except LookupError as e:
        raise typer.BadParameter(str(e), param_hint="--from") from None

    try:
        with httpx.Client() as http:
            client = OpenMeteoClient(http, JsonCache(default_cache_dir()), config)
            rows = client.daily(places)
    except OpenMeteoError as e:
        typer.echo(f"Open-Meteo request failed: {e}", err=True)
        raise typer.Exit(1) from None

    available = sorted({r.date for r in rows})
    if date not in available:
        span = f"{available[0]}..{available[-1]}" if available else "none"
        raise typer.BadParameter(f"{date} is outside the forecast ({span})", param_hint="DAY")

    weather = {r.place_id: r for r in rows if r.date == date}
    ranking = rank_day(date, start, places, weather, max_minutes)
    ranking = ranking.model_copy(update={"places": ranking.places[:limit]})
    if as_json:
        typer.echo(ranking.model_dump_json(indent=2))
    else:
        typer.echo(render(ranking, tz))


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
            f"{strings.number(r.weather.tmax_c, 0)}°",
            strings.note(r.note),
            f"~{strings.duration(r.travel.minutes)}",
        )
        for i, r in enumerate(ranking.places, 1)
    ]
    table = [strings.COLUMNS, *rows]
    widths = [max(len(row[c]) for row in table) for c in range(len(strings.COLUMNS))]
    right = {0, 2, 3, 4, 6}
    for row in table:
        cells = (
            v.rjust(w) if c in right else v.ljust(w)
            for c, (v, w) in enumerate(zip(row, widths, strict=True))
        )
        lines.append("  ".join(cells).rstrip())
    lines += ["", strings.TRAVEL_ESTIMATE, strings.source(ranking.places[0].weather.run, tz)]
    return "\n".join(lines)
