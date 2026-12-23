import pytest
from conftest import make_day, make_place, make_weather

from sunward import config, travel
from sunward.models import Origin, Place
from sunward.places import curated_places, resolve_origin
from sunward.ranking import rank_day

MUNICH = Origin(id="muenchen", name="München", lat=48.137, lon=11.575)


def catalogue() -> tuple[Place, ...]:
    munich_district = make_place("gn-1", 48.1, 11.5).model_copy(
        update={"name": "München", "population": 900}
    )
    munich = make_place("gn-2", 48.137, 11.575).model_copy(
        update={"name": "München", "population": 1_500_000}
    )
    return (munich_district, munich, *curated_places())


def test_curated_places_load() -> None:
    assert any(p.name == "Zugspitze" and p.kind == "peak" for p in curated_places())


def test_curated_places_are_unique_and_in_region() -> None:
    places = curated_places()
    assert len({p.id for p in places}) == len(places)
    assert all(config.REGION.contains(p.lat, p.lon) for p in places)


def test_name_lookup_prefers_most_populous() -> None:
    assert resolve_origin(catalogue(), "münchen").id == "gn-2"


def test_origin_from_coordinates() -> None:
    origin = resolve_origin((), " 47.5, 11.1 ")
    assert (origin.lat, origin.lon) == (47.5, 11.1)


def test_unknown_origin() -> None:
    with pytest.raises(LookupError):
        resolve_origin(catalogue(), "Atlantis")


def test_estimate_munich_garmisch() -> None:
    garmisch = make_place("garmisch", 47.492, 11.095)
    km = travel.haversine_km(MUNICH.lat, MUNICH.lon, garmisch.lat, garmisch.lon)
    assert 79 < km < 82
    t = travel.estimate(MUNICH, garmisch)
    assert t.source == "estimate"
    assert 85 <= t.minutes <= 92


def test_estimate_at_origin_is_zero() -> None:
    assert travel.estimate(MUNICH, make_place("x", MUNICH.lat, MUNICH.lon)).minutes == 0


def test_travel_times_match_the_ranking() -> None:
    places = [make_place("near", 48.0, 11.5), make_place("far", 47.4, 11.0)]
    times = travel.estimate_all(MUNICH, places)
    ranking = rank_day(make_day(*((p, make_weather(p.id)) for p in places)), MUNICH, 24 * 60, 10)
    assert times.origin_id == MUNICH.id
    assert times.minutes == {r.place.id: r.travel.minutes for r in ranking.places}


def test_rank_by_sunshine_then_drive_within_limit() -> None:
    near = make_place("near", 48.0, 11.5)
    far = make_place("far", 47.4, 11.0)
    sunnier = make_place("sunnier", 47.6, 11.4)
    too_far = make_place("toofar", 46.0, 11.0)
    day = make_day(
        (near, make_weather("near", sunshine_h=6.02)),
        (far, make_weather("far", sunshine_h=6.04)),  # equal to 0.1 h: drive decides
        (sunnier, make_weather("sunnier", sunshine_h=7.0)),
        (too_far, make_weather("toofar", sunshine_h=8.0)),
    )
    ranking = rank_day(day, MUNICH, 120, 10)
    assert [r.place.id for r in ranking.places] == ["sunnier", "near", "far"]
    assert ranking.run == day.run
    assert [r.place.id for r in rank_day(day, MUNICH, 120, 1).places] == ["sunnier"]
