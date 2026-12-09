import pytest
from conftest import make_place, make_weather

from sunward import daily, strings
from sunward.models import NoteKind


@pytest.mark.parametrize(
    ("values", "kind"),
    [
        ({"precipitation_mm": 1.0, "gust_max_kmh": 80, "sunshine_h": 8}, NoteKind.WET),
        ({"precipitation_mm": 0.94, "gust_max_kmh": 60}, NoteKind.GUSTY),
        ({"sunshine_h": 6}, NoteKind.SUNNY),  # 6 / 8.5 h ≥ 70 %
        ({"sunshine_h": 0.4}, NoteKind.DULL),  # shown as 0 h
        ({"sunshine_h": 0.6}, NoteKind.MIXED),  # shown as 1 h
    ],
)
def test_note_follows_priority_order(values: dict[str, float], kind: NoteKind) -> None:
    assert daily.note(make_weather(**values)).kind is kind


def test_sun_share_is_relative_to_daylight_and_capped() -> None:
    assert daily.sun_share(make_weather(sunshine_h=4, daylight_h=8)) == 0.5
    assert daily.sun_share(make_weather(sunshine_h=9, daylight_h=8.5)) == 1.0
    assert daily.sun_share(make_weather(sunshine_h=0, daylight_h=0)) == 0.0


@pytest.mark.parametrize(
    ("share", "sun_class"),
    [(0.0, 0), (0.149, 0), (0.15, 1), (0.399, 1), (0.4, 2), (0.6, 3), (0.799, 3), (0.8, 4), (1, 4)],
)
def test_sun_class_bounds_are_inclusive_below(share: float, sun_class: int) -> None:
    assert daily.sun_class(share) == sun_class


def test_stored_precision_rounds_half_away_from_zero() -> None:
    w = make_weather(
        sunshine_h=7.5,
        daylight_h=8.56,
        tmax_c=-2.5,
        tmin_c=2.5,
        precipitation_mm=1.25,
        gust_max_kmh=59.5,
    )
    assert (w.sunshine_h, w.daylight_h, w.tmax_c, w.tmin_c) == (8, 8.6, -3, 3)
    assert (w.precipitation_mm, w.gust_max_kmh) == (1.3, 60)
    assert w.model_dump_json().count(".") == 2  # only daylight and precipitation
    place = make_place("x", 47.123456, 11.987654)
    assert (place.lat, place.lon) == (47.1235, 11.9877)


def test_note_text_is_german() -> None:
    assert strings.note(daily.note(make_weather(precipitation_mm=2.44))) == "Regen / Schnee 2,4 mm"
    assert strings.note(daily.note(make_weather(gust_max_kmh=72.4))) == "Böen 72 km/h"


def test_number_has_no_negative_zero() -> None:
    assert strings.number(-0.4, 0) == "0"
