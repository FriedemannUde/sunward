import pytest
from conftest import DAY, make_place, make_weather

from sunward import travel
from sunward.models import Origin
from sunward.places import resolve_origin, seed_places
from sunward.ranking import rank_day

MUNICH = Origin(id="muenchen", name="München", lat=48.137, lon=11.575)


def test_seed_places_load() -> None:
    places = seed_places()
    assert len(places) > 100
    assert resolve_origin(places, "münchen").id == "muenchen"
    assert resolve_origin(places, "Garmisch-Partenkirchen").name == "Garmisch-Partenkirchen"


def test_origin_from_coordinates() -> None:
    origin = resolve_origin((), " 47.5, 11.1 ")
    assert (origin.lat, origin.lon) == (47.5, 11.1)


def test_unknown_origin() -> None:
    with pytest.raises(LookupError):
        resolve_origin(seed_places(), "Atlantis")


def test_estimate_munich_garmisch() -> None:
    garmisch = make_place("garmisch", 47.492, 11.095)
    km = travel.haversine_km(MUNICH.lat, MUNICH.lon, garmisch.lat, garmisch.lon)
    assert 79 < km < 82
    t = travel.estimate(MUNICH, garmisch)
    assert t.source == "estimate"
    assert 85 <= t.minutes <= 92


def test_estimate_at_origin_is_zero() -> None:
    assert travel.estimate(MUNICH, make_place("x", MUNICH.lat, MUNICH.lon)).minutes == 0


def test_rank_by_sunshine_then_drive_within_limit() -> None:
    near = make_place("near", 48.0, 11.5)
    far = make_place("far", 47.4, 11.0)
    sunnier = make_place("sunnier", 47.6, 11.4)
    too_far = make_place("toofar", 46.0, 11.0)
    weather = {
        "near": make_weather("near", sunshine_h=6.02),
        "far": make_weather("far", sunshine_h=6.04),  # equal to 0.1 h: drive decides
        "sunnier": make_weather("sunnier", sunshine_h=7.0),
        "toofar": make_weather("toofar", sunshine_h=8.0),
    }
    ranking = rank_day(DAY, MUNICH, [near, far, sunnier, too_far], weather, 120)
    assert [r.place.id for r in ranking.places] == ["sunnier", "near", "far"]
