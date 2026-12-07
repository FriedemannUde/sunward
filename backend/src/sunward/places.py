"""Place catalogue: imported GeoNames towns plus bundled curated peaks."""

import re
from importlib.resources import files
from pathlib import Path

from pydantic import TypeAdapter, ValidationError

from sunward.models import Origin, Place

_PLACES = TypeAdapter(list[Place])
_COORDINATES = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$")
PLACES_FILE = "places.json"


class PlacesNotImportedError(RuntimeError):
    pass


def curated_peaks() -> list[Place]:
    return _PLACES.validate_json(files("sunward").joinpath("data/peaks.json").read_bytes())


def save_places(data_dir: Path, places: list[Place]) -> Path:
    path = data_dir / PLACES_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(_PLACES.dump_json(places, indent=1))
    tmp.replace(path)
    return path


def load_places(data_dir: Path) -> tuple[Place, ...]:
    path = data_dir / PLACES_FILE
    try:
        imported = _PLACES.validate_json(path.read_bytes())
    except FileNotFoundError:
        raise PlacesNotImportedError("no places imported; run `sunward places import`") from None
    except ValidationError as e:
        raise PlacesNotImportedError(f"{path} is invalid; run `sunward places import`") from e
    places = (*imported, *curated_peaks())
    if len({p.id for p in places}) != len(places):
        raise ValueError("place catalogue contains duplicate ids")
    return places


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
