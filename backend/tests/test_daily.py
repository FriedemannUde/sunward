import pytest
from conftest import make_weather

from sunward import daily, strings
from sunward.models import NoteKind


@pytest.mark.parametrize(
    ("values", "kind"),
    [
        ({"precipitation_mm": 1.0, "gust_max_kmh": 80, "sunshine_h": 8}, NoteKind.WET),
        ({"precipitation_mm": 0.9, "gust_max_kmh": 60}, NoteKind.GUSTY),
        ({"sunshine_h": 5.95}, NoteKind.SUNNY),  # 70 % of 8.5 h
        ({"sunshine_h": 0.9}, NoteKind.DULL),
        ({"sunshine_h": 3.0}, NoteKind.MIXED),
    ],
)
def test_note_follows_priority_order(values: dict[str, float], kind: NoteKind) -> None:
    assert daily.note(make_weather(**values)).kind is kind


def test_sun_share_is_relative_to_daylight_and_capped() -> None:
    assert daily.sun_share(make_weather(sunshine_h=4.25, daylight_h=8.5)) == 0.5
    assert daily.sun_share(make_weather(sunshine_h=8.6, daylight_h=8.5)) == 1.0
    assert daily.sun_share(make_weather(sunshine_h=0, daylight_h=0)) == 0.0


def test_note_text_is_german() -> None:
    assert strings.note(daily.note(make_weather(precipitation_mm=2.44))) == "Regen / Schnee 2,4 mm"
    assert strings.note(daily.note(make_weather(gust_max_kmh=72.4))) == "Böen 72 km/h"


def test_number_has_no_negative_zero() -> None:
    assert strings.number(-0.4, 0) == "0"
