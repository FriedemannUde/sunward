"""Place lookup and the bundled curated places; the catalogue itself lives in the store."""

import math
from collections.abc import Mapping
from functools import lru_cache
from importlib.resources import files

from pydantic import TypeAdapter

from sunward.models import Landmark, Place

_PLACES = TypeAdapter(list[Place])
EARTH_RADIUS_KM = 6371.0
LANDMARK_POPULATION = 10_000


def curated_places() -> list[Place]:
    return _PLACES.validate_json(files("sunward").joinpath("data/curated.json").read_bytes())


def find_place(places: tuple[Place, ...], query: str) -> Place | None:
    """Match by id or name, case-insensitive; the most populous wins among equal names."""
    key = query.strip().casefold()
    matches = [p for p in places if key in (p.id, p.name.casefold())]
    return max(matches, key=lambda p: p.population or 0, default=None)


@lru_cache(maxsize=1)  # the same for every day, and every place is compared with every town
def landmarks(places: tuple[Place, ...]) -> Mapping[str, Landmark]:
    """The nearest larger town of every place that is none itself, by place id."""
    towns = [p for p in places if (p.population or 0) >= LANDMARK_POPULATION]
    if not towns:
        return {}
    found = {}
    for place in set(places).difference(towns):
        distance, name = min((distance_km(place, town), town.name) for town in towns)
        found[place.id] = Landmark(name=name, distance_km=distance)
    return found


def distance_km(a: Place, b: Place) -> float:
    p1, p2 = math.radians(a.lat), math.radians(b.lat)
    dp, dl = p2 - p1, math.radians(b.lon - a.lon)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))
