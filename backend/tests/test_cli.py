import datetime as dt
from zoneinfo import ZoneInfo

import pytest
import typer
from conftest import DAY, make_place, make_weather

from sunward.cli import parse_day, parse_duration, render
from sunward.models import Origin
from sunward.ranking import rank_day

MONDAY = dt.date(2026, 12, 7)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("heute", MONDAY),
        ("morgen", dt.date(2026, 12, 8)),
        ("mo", MONDAY),
        ("Sa", dt.date(2026, 12, 12)),
        ("so", dt.date(2026, 12, 13)),
        ("2026-12-10", dt.date(2026, 12, 10)),
    ],
)
def test_parse_day(value: str, expected: dt.date) -> None:
    assert parse_day(value, MONDAY) == expected


@pytest.mark.parametrize(
    ("value", "minutes"), [("2h", 120), ("90m", 90), ("1h30m", 90), ("1:30", 90), ("45min", 45)]
)
def test_parse_duration(value: str, minutes: int) -> None:
    assert parse_duration(value) == minutes


@pytest.mark.parametrize("value", ["", "h", "2x", "1:xx", "soon"])
def test_parse_duration_rejects(value: str) -> None:
    with pytest.raises(typer.BadParameter):
        parse_duration(value)


def test_render_shows_source_and_estimate_marker() -> None:
    origin = Origin(id="o", name="München", lat=48.137, lon=11.575)
    place = make_place("garmisch", 47.492, 11.095)
    ranking = rank_day(
        DAY, origin, [place], {"garmisch": make_weather("garmisch", sunshine_h=7.5)}, 120
    )
    text = render(ranking, ZoneInfo("Europe/Berlin"))
    assert "Sa, 12.12.2026" in text
    assert "7,5 h" in text
    assert "sonnig" in text
    assert "~1:" in text
    assert "Fahrzeiten geschätzt" in text
    assert "Quelle: Open-Meteo (best_match), Referenzlauf dwd_icon_d2 07.12. 06 UTC" in text
