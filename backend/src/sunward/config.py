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


# Northern Alps and foreland around Munich.
REGION = Region(west=8.9, south=46.75, east=13.9, north=48.85)
# Place density: ~2,450 places, three ingests a day fit the Open-Meteo free tier.
MIN_POPULATION = 500
DEFAULT_ORIGIN = "München"
MAX_DRIVE_HOURS = (1, 2, 3, 4)  # the choices the web app offers
RANKING_LIMIT = 10


class ConfigError(RuntimeError):
    pass


def repo_root(start: Path | None = None) -> Path:
    """The main checkout: the nearest ancestor with a `.git` directory (worktrees have a file)."""
    here = (start or Path.cwd()).resolve()
    for directory in (here, *here.parents):
        if (directory / ".git").is_dir():
            return directory
    raise ConfigError("not inside the sunward repository; set SUNWARD_DATA_DIR and friends")


def _directory(variable: str, name: str) -> Path:
    return Path(os.environ.get(variable) or repo_root() / name)


def data_dir() -> Path:
    """Worktree of the `data` branch: the versioned data ledger."""
    return _directory("SUNWARD_DATA_DIR", "data")


def cache_dir() -> Path:
    """Re-creatable downloads and raw responses; gitignored."""
    return _directory("SUNWARD_CACHE_DIR", "cache")


def export_dir() -> Path:
    """Static files for the web app, served as they are; gitignored."""
    return _directory("SUNWARD_EXPORT_DIR", "out")


def audit_log() -> Path:
    """Every outgoing HTTP request, one JSON line each; gitignored."""
    return Path(os.environ.get("SUNWARD_AUDIT_LOG") or repo_root() / "logs" / "audit.jsonl")
