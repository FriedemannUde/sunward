import json
from collections import Counter
from pathlib import Path

import httpx
import pytest

from sunward import http


def records(log: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in log.read_text().splitlines()]


def test_every_request_is_audited(tmp_path: Path) -> None:
    log = tmp_path / "logs" / "audit.jsonl"
    counts: Counter[str] = Counter()
    transport = httpx.MockTransport(lambda r: httpx.Response(200, content=b"abc"))
    with http.client("open-meteo", log, counts, transport=transport) as c:
        c.get("https://api.example.com/v1/forecast", params={"latitude": "47.5"})
        c.get("https://api.example.com/meta.json")
    first, second = records(log)
    assert first["source"] == "open-meteo"
    assert first["method"] == "GET"
    assert first["url"] == "https://api.example.com/v1/forecast?latitude=47.5"
    assert first["status"] == 200
    assert first["bytes"] == 3
    assert second["url"] == "https://api.example.com/meta.json"
    assert counts == {"open-meteo": 2}


def test_failed_requests_are_audited(tmp_path: Path) -> None:
    log = tmp_path / "audit.jsonl"

    def fail(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=request)

    with (
        http.client("geonames", log, transport=httpx.MockTransport(fail)) as c,
        pytest.raises(httpx.ConnectError),
    ):
        c.get("https://download.example.com/cities500.zip")
    (record,) = records(log)
    assert record["error"] == "ConnectError"
    assert "status" not in record


def test_credentials_never_reach_the_log(tmp_path: Path) -> None:
    log = tmp_path / "audit.jsonl"
    transport = httpx.MockTransport(lambda r: httpx.Response(204))
    with http.client("maptiler", log, transport=transport) as c:
        c.get("https://user:pw@tiles.example.com/x?key=SECRET&api_key=S2&z=5")
    text = log.read_text()
    assert "SECRET" not in text
    assert "S2" not in text
    assert "pw" not in text
    assert "z=5" in text


def test_user_agent_is_set(tmp_path: Path) -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.headers["user-agent"])
        return httpx.Response(204)

    with http.client("x", tmp_path / "a.jsonl", transport=httpx.MockTransport(handler)) as c:
        c.get("https://example.com")
    assert seen == [http.USER_AGENT]
