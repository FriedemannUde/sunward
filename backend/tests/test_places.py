from conftest import make_place

from sunward import config
from sunward.models import Place
from sunward.places import curated_places, find_place, landmarks


def make_town(id: str, name: str, population: int, lat: float, lon: float) -> Place:
    place = make_place(id, lat, lon)
    return place.model_copy(update={"name": name, "population": population})


MUNICH = make_town("gn-2", "München", 1_500_000, 48.137, 11.575)
GARMISCH = make_town("gn-3", "Garmisch-Partenkirchen", 27_000, 47.492, 11.095)


def test_curated_places_load() -> None:
    assert any(p.name == "Zugspitze" and p.kind == "peak" for p in curated_places())


def test_curated_places_are_unique_and_in_region() -> None:
    places = curated_places()
    assert len({p.id for p in places}) == len(places)
    assert all(config.REGION.contains(p.lat, p.lon) for p in places)


def test_name_lookup_prefers_most_populous() -> None:
    namesake = make_town("gn-1", "München", 900, 48.1, 11.5)
    found = find_place((namesake, MUNICH, *curated_places()), "münchen")
    assert found == MUNICH


def test_unknown_place() -> None:
    assert find_place((MUNICH,), "Atlantis") is None


def test_landmark_is_the_nearest_larger_town() -> None:
    village = make_town("gn-4", "Grainau", 3_500, 47.475, 11.024)
    found = landmarks((MUNICH, village, GARMISCH))
    assert set(found) == {village.id}
    assert found[village.id].name == "Garmisch-Partenkirchen"
    assert 5 <= found[village.id].distance_km <= 6


def test_no_landmark_without_larger_towns() -> None:
    assert landmarks((make_place("a"),)) == {}
