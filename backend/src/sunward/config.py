"""Configuration: region, place density and local directories."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Region:
    west: float
    south: float
    east: float
    north: float

    def contains(self, lat: float, lon: float) -> bool:
        return self.south <= lat <= self.north and self.west <= lon <= self.east


# Alps and foreland around Munich, as in the prototype (concept §12).
REGION = Region(west=8.9, south=46.75, east=13.9, north=48.85)
# Place density against the Open-Meteo budget: see docs/decisions/0006-place-catalogue.md.
MIN_POPULATION = 1000


def cache_dir() -> Path:
    """Re-creatable downloads and responses."""
    return Path(os.environ.get("SUNWARD_CACHE_DIR") or Path.home() / ".cache" / "sunward")


def data_dir() -> Path:
    """Local store of imported data."""
    return Path(os.environ.get("SUNWARD_DATA_DIR") or Path.home() / ".local" / "share" / "sunward")
