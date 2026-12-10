import datetime as dt
import io
import zipfile
from pathlib import Path

import httpx
import pytest

from sunward.config import Region
from sunward.models import PlaceKind
from sunward.sources.geonames import (
    PEAK_CODES,
    GeoNamesError,
    find_candidates,
    german_names,
    import_places,
    parse_cities,
    parse_places,
)

REGION = Region(west=10.0, south=47.0, east=12.0, north=48.5)


def city(
    gid: int,
    name: str,
    lat: float = 47.5,
    lon: float = 11.0,
    code: str = "PPL",
    population: int = 5000,
    country: str = "DE",
    elevation: str = "",
    dem: str = "700",
) -> str:
    cols = [str(gid), name, name, "", str(lat), str(lon), "P", code, country, "", "02", "", "", ""]
    cols += [str(population), elevation, dem, "Europe/Berlin", "2024-01-01"]
    return "\t".join(cols) + "\n"


def alt(gid: int, name: str, lang: str = "de", flags: str = "\t\t\t", to: str = "") -> str:
    preferred, short, colloquial, historic = flags.split("\t")
    cols = ["1", str(gid), lang, name, preferred, short, colloquial, historic, "", to]
    return "\t".join(cols) + "\n"


def test_parse_cities_filters_region_code_and_population() -> None:
    lines = [
        city(1, "Garmisch-Partenkirchen", elevation="708"),
        city(2, "Schwabing", code="PPLX"),
        city(3, "Weiler", population=300),
        city(4, "Wien", lat=48.2, lon=16.4),
        "broken\trow\n",
        city(5, "Oben", dem="-9999"),
    ]
    places = parse_cities(lines, REGION, min_population=1000)
    assert [p.name for p in places] == ["Garmisch-Partenkirchen", "Oben"]
    first = places[0]
    assert (first.id, first.source_id, first.country_code) == ("gn-1", "geonames:1", "DE")
    assert first.elevation_m == 708
    assert places[1].elevation_m is None


def test_parse_places_filters_code_and_elevation_not_population() -> None:
    lines = [
        city(1, "Zugspitze", code="PK", population=0, elevation="2962"),
        city(2, "Wank", code="MT", population=0, elevation="", dem="1780"),
        city(3, "Hügel", code="PK", population=0, elevation="900"),
        city(4, "Kühtai", code="PPL", population=39, elevation="2017"),
        city(5, "Ohne Höhe", code="PK", population=0, dem="-9999"),
        city(6, "Ortler", code="PK", population=0, elevation="3905", lat=46.5),
    ]
    peaks = parse_places(lines, REGION, PEAK_CODES, PlaceKind.PEAK, 1000)
    assert [(p.name, p.elevation_m, p.population) for p in peaks] == [
        ("Zugspitze", 2962, None),
        ("Wank", 1780, None),
    ]
    assert all(p.kind is PlaceKind.PEAK for p in peaks)


def test_german_names_rules() -> None:
    names = {1: "Munich", 2: "Vipiteno", 3: "Garmisch", 4: "Rio di Pusteria", 5: "Bolzano"}
    lines = [
        alt(1, "Muenchen"),
        alt(1, "München", flags="1\t\t\t"),
        alt(1, "Munich", lang="en"),
        alt(2, "Sterzing"),
        alt(3, "Garmisch"),
        alt(3, "Garmisch-Partenkirchen"),
        alt(4, "Mühlbach im Pustertal"),
        alt(4, "Mühlbach"),
        alt(5, "Botzen", flags="1\t\t\t1"),  # historic
        alt(5, "Bozzen", flags="1\t\t1\t"),  # colloquial
        alt(5, "Boozen", flags="1\t\t\t", to="1920"),  # no longer valid
    ]
    assert german_names(lines, names) == {1: "München", 2: "Sterzing", 4: "Mühlbach"}


def zip_bytes(member: str, text: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr(member, text)
    return buffer.getvalue()


class FakeGeoNames:
    def __init__(self) -> None:
        self.requests: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request.url.path)
        if request.url.path.endswith("cities500.zip"):
            body = zip_bytes(
                "cities500.txt", city(1, "Munich") + city(2, "Innsbruck", country="AT")
            )
        elif request.url.path.endswith("DE.zip"):
            body = zip_bytes("DE.txt", alt(1, "München", flags="1\t\t\t"))
        elif request.url.path.endswith("AT.zip"):
            body = zip_bytes("AT.txt", "")
        else:
            return httpx.Response(404)
        return httpx.Response(200, content=body)


def test_import_downloads_once_and_applies_german_names(tmp_path: Path) -> None:
    api = FakeGeoNames()
    http = httpx.Client(transport=httpx.MockTransport(api))
    places = import_places(http, tmp_path, REGION, 1000)
    assert [p.name for p in places] == ["München", "Innsbruck"]
    assert len(api.requests) == 3
    import_places(http, tmp_path, REGION, 1000)
    assert len(api.requests) == 3


def test_stale_download_is_refreshed(tmp_path: Path) -> None:
    api = FakeGeoNames()
    http = httpx.Client(transport=httpx.MockTransport(api))
    import_places(http, tmp_path, REGION, 1000)
    later = dt.datetime.now(dt.UTC) + dt.timedelta(days=31)
    import_places(http, tmp_path, REGION, 1000, now=lambda: later)
    assert len(api.requests) == 6


def test_non_zip_download_fails(tmp_path: Path) -> None:
    http = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, text="<html>")))
    with pytest.raises(GeoNamesError, match="zip"):
        import_places(http, tmp_path, REGION, 1000)


def test_candidates_read_country_dumps_highest_first(tmp_path: Path) -> None:
    def api(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("cities500.zip"):
            body = zip_bytes("cities500.txt", city(1, "Innsbruck", country="AT"))
        elif path.endswith("alternatenames/AT.zip"):
            body = zip_bytes("AT.txt", alt(11, "Kühtai", flags="1\t\t\t"))
        elif path.endswith("/AT.zip"):
            body = zip_bytes(
                "AT.txt",
                city(10, "Obergurgl", population=0, elevation="1907", country="AT")
                + city(11, "Kuehtai", population=39, elevation="2017", country="AT")
                + city(12, "Silz", population=2600, elevation="654", country="AT"),
            )
        else:
            return httpx.Response(404)
        return httpx.Response(200, content=body)

    http = httpx.Client(transport=httpx.MockTransport(api))
    towns = find_candidates(http, tmp_path, REGION, PlaceKind.TOWN, 1000)
    assert [(p.name, p.population) for p in towns] == [("Kühtai", 39), ("Obergurgl", 0)]
