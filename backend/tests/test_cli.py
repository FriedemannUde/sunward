import datetime as dt
from zoneinfo import ZoneInfo

import pytest
from conftest import DAY, RUN, make_day, make_hours, make_place, make_weather

from sunward.cli import parse_day, render_day, render_hours
from sunward.daily import map_day
from sunward.hourly import place_hours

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


def test_render_day_lists_places_by_name_with_source() -> None:
    places = [make_place(id) for id in ("b", "a")]
    day = make_day(*((p, make_weather(p.id, sunshine_h=7.5)) for p in places))
    text = render_day(map_day(day), ZoneInfo("Europe/Berlin"))
    title, _, _, first, second, _, source = text.splitlines()
    assert title == "Sa, 12.12.2026"
    assert first.split() == ["A", "7,5", "h", "88", "%", "3°", "sonnig"]
    assert second.startswith("B")
    assert source.startswith(
        "Quelle: Open-Meteo (best_match), Referenzlauf dwd_icon_d2 07.12. 06 UTC"
    )


def test_render_hours_lists_the_day() -> None:
    header, *rows = render_hours(place_hours("a", RUN, [make_hours()]).days[DAY])[:25]
    assert header.split() == ["Uhr", "Wetter", "Temp.", "Niederschlag", "Wolken"]
    assert [row.split()[0] for row in rows] == [f"{h:02d}" for h in range(24)]
    assert rows[0].split() == ["00", "klar", "3°", "0,0", "mm", "0", "%"]
