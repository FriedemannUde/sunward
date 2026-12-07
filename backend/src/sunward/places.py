"""Place catalogue. Seed list from the prototype until the GeoNames import exists."""

import re
from functools import cache
from importlib.resources import files

from pydantic import TypeAdapter

from sunward.models import Origin, Place

_PLACES = TypeAdapter(list[Place])
_COORDINATES = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$")


@cache
def seed_places() -> tuple[Place, ...]:
    raw = files("sunward").joinpath("data/seed_places.json").read_bytes()
    places = _PLACES.validate_json(raw)
    if len({p.id for p in places}) != len(places):
        raise ValueError("seed places contain duplicate ids")
    return tuple(places)


def find_place(places: tuple[Place, ...], query: str) -> Place | None:
    key = query.strip().casefold()
    return next((p for p in places if key in (p.id, p.name.casefold())), None)


def resolve_origin(places: tuple[Place, ...], query: str) -> Origin:
    """Resolve a place name/id or "lat,lon" to an origin."""
    if match := _COORDINATES.match(query):
        lat, lon = float(match[1]), float(match[2])
        return Origin(id=f"{lat:.4f},{lon:.4f}", name=f"{lat:.4f}, {lon:.4f}", lat=lat, lon=lon)
    place = find_place(places, query)
    if place is None:
        raise LookupError(f"unknown place: {query!r}")
    return Origin(id=place.id, name=place.name, lat=place.lat, lon=place.lon)
