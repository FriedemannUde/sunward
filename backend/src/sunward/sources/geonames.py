"""GeoNames place import (CC BY 4.0); see docs/decisions/0006-place-catalogue.md.

Downloads `cities500` and per-country alternate names once, keeps them for
`MAX_AGE`, and turns populated places within the region into `Place`s with
their preferred German name.
"""

import datetime as dt
import io
import logging
import zipfile
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path

import httpx
from pydantic import ValidationError

from sunward.config import Region
from sunward.models import Place, PlaceKind

log = logging.getLogger(__name__)

BASE_URL = "https://download.geonames.org/export/dump"
MAX_AGE = dt.timedelta(days=30)
MAX_DOWNLOAD_BYTES = 100 * 1024 * 1024
# Populated places; excludes sections (PPLX), historical, abandoned and destroyed places.
POPULATED_CODES = frozenset(
    {
        "PPL",
        "PPLA",
        "PPLA2",
        "PPLA3",
        "PPLA4",
        "PPLA5",
        "PPLC",
        "PPLF",
        "PPLG",
        "PPLL",
        "PPLR",
        "PPLS",
    }
)
_CITY_COLUMNS = 19
_NO_DEM = -9999


class GeoNamesError(RuntimeError):
    pass


def import_places(
    http: httpx.Client,
    cache_dir: Path,
    region: Region,
    min_population: int,
    *,
    now: Callable[[], dt.datetime] = lambda: dt.datetime.now(dt.UTC),
) -> list[Place]:
    cities = _download(http, f"{BASE_URL}/cities500.zip", cache_dir / "cities500.zip", now())
    places = parse_cities(_lines(cities, "cities500.txt"), region, min_population)
    current = {_geoname_id(p): p.name for p in places}
    german: dict[int, str] = {}
    for country in sorted({p.country_code for p in places if p.country_code}):
        path = _download(
            http,
            f"{BASE_URL}/alternatenames/{country}.zip",
            cache_dir / f"alternatenames-{country}.zip",
            now(),
        )
        german |= german_names(_lines(path, f"{country}.txt"), current)
    return [
        p.model_copy(update={"name": german[_geoname_id(p)]}) if _geoname_id(p) in german else p
        for p in places
    ]


def _geoname_id(place: Place) -> int:
    return int(place.source_id.removeprefix("geonames:"))


def parse_cities(lines: Iterable[str], region: Region, min_population: int) -> list[Place]:
    """Rows of the GeoNames `geoname` table; malformed rows are skipped."""
    places, skipped = [], 0
    for line in lines:
        cols = line.rstrip("\n").split("\t")
        if len(cols) != _CITY_COLUMNS:
            skipped += 1
            continue
        try:
            gid, lat, lon = int(cols[0]), float(cols[4]), float(cols[5])
            population = int(cols[14] or 0)
            dem = int(cols[16] or _NO_DEM)
            elevation = float(cols[15]) if cols[15] else (None if dem == _NO_DEM else float(dem))
        except ValueError:
            skipped += 1
            continue
        if cols[7] not in POPULATED_CODES or population < min_population:
            continue
        if not region.contains(lat, lon):
            continue
        try:
            places.append(
                Place(
                    id=f"gn-{gid}",
                    name=cols[1].strip(),
                    lat=lat,
                    lon=lon,
                    elevation_m=elevation,
                    kind=PlaceKind.TOWN,
                    population=population,
                    country_code=cols[8],
                    source_id=f"geonames:{gid}",
                )
            )
        except ValidationError:
            skipped += 1
    if skipped:
        log.warning("skipped %d malformed GeoNames rows", skipped)
    return places


def german_names(lines: Iterable[str], names: dict[int, str]) -> dict[int, str]:
    """German names that should replace the GeoNames main name, by geoname id.

    Considers current, non-colloquial, non-historic `de` names. Picks the
    preferred one; else keeps the main name if it is one of them; else the
    shortest (South Tyrol rarely marks a preferred German name).
    """
    candidates: dict[int, list[tuple[bool, str]]] = {}
    for line in lines:
        cols = line.rstrip("\n").split("\t")
        if len(cols) < 8 or cols[2] != "de":
            continue
        is_colloquial, is_historic = cols[6] == "1", cols[7] == "1"
        ended = len(cols) > 9 and cols[9] != ""
        name = cols[3].strip()
        if is_colloquial or is_historic or ended or not name or len(name) > 200:
            continue
        try:
            gid = int(cols[1])
        except ValueError:
            continue
        if gid in names:
            candidates.setdefault(gid, []).append((cols[4] == "1", name))

    chosen: dict[int, str] = {}
    for gid, options in candidates.items():
        preferred = [n for is_preferred, n in options if is_preferred]
        if preferred:
            chosen[gid] = preferred[0]
        elif names[gid] not in {n for _, n in options}:
            chosen[gid] = min((n for _, n in options), key=lambda n: (len(n), n))
    return {gid: n for gid, n in chosen.items() if n != names[gid]}


def _download(http: httpx.Client, url: str, path: Path, now: dt.datetime) -> Path:
    if path.exists():
        age = now - dt.datetime.fromtimestamp(path.stat().st_mtime, dt.UTC)
        if age < MAX_AGE and zipfile.is_zipfile(path):
            return path
    log.info("downloading %s", url)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    try:
        with http.stream("GET", url, timeout=120, follow_redirects=True) as response:
            if not response.is_success:
                raise GeoNamesError(f"HTTP {response.status_code} for {url}")
            size = 0
            with tmp.open("wb") as f:
                for chunk in response.iter_bytes():
                    size += len(chunk)
                    if size > MAX_DOWNLOAD_BYTES:
                        raise GeoNamesError(f"{url} exceeds {MAX_DOWNLOAD_BYTES} bytes")
                    f.write(chunk)
    except httpx.HTTPError as e:
        raise GeoNamesError(f"download failed: {type(e).__name__} for {url}") from e
    if not zipfile.is_zipfile(tmp):
        tmp.unlink()
        raise GeoNamesError(f"{url} did not return a zip archive")
    tmp.replace(path)
    return path


def _lines(archive: Path, member: str) -> Iterator[str]:
    with zipfile.ZipFile(archive) as z:
        try:
            raw = z.open(member)
        except KeyError:
            raise GeoNamesError(f"{archive.name} has no {member}") from None
        with raw, io.TextIOWrapper(raw, encoding="utf-8") as text:
            yield from text
