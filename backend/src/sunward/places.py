"""Place lookup and the bundled curated places; the catalogue itself lives in the store."""

import re
from importlib.resources import files

from pydantic import TypeAdapter

from sunward.models import Origin, Place

_PLACES = TypeAdapter(list[Place])
_COORDINATES = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$")


def curated_places() -> list[Place]:
    return _PLACES.validate_json(files("sunward").joinpath("data/curated.json").read_bytes())


def find_place(places: tuple[Place, ...], query: str) -> Place | None:
    """Match by id or name, case-insensitive; the most populous wins among equal names."""
    key = query.strip().casefold()
    matches = [p for p in places if key in (p.id, p.name.casefold())]
    return max(matches, key=lambda p: p.population or 0, default=None)


def resolve_origin(places: tuple[Place, ...], query: str) -> Origin:
    """Resolve a place name/id or "lat,lon" to an origin."""
    if match := _COORDINATES.match(query):
        lat, lon = float(match[1]), float(match[2])
        return Origin(id=f"{lat:.4f},{lon:.4f}", name=f"{lat:.4f}, {lon:.4f}", lat=lat, lon=lon)
    place = find_place(places, query)
    if place is None:
        raise LookupError(f"unknown place: {query!r}")
    return Origin(id=place.id, name=place.name, lat=place.lat, lon=place.lon)
