"""The one way to make HTTP requests: every request is written to the audit log.

`client()` wraps the transport, so each request (including failed ones) is
recorded with source, method, URL, status, size and duration. Credentials in
query parameters and headers never reach the log.
"""

import datetime as dt
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

import httpx

USER_AGENT = "sunward/0.1"
# Longer than the pauses of a throttled client, so that its requests share a connection.
KEEPALIVE_S = 60
_SECRET = re.compile(r"key|token|secret|password|signature", re.IGNORECASE)


class AuditTransport(httpx.BaseTransport):
    def __init__(
        self, inner: httpx.BaseTransport, log: Path, source: str, counts: Counter[str]
    ) -> None:
        self.inner = inner
        self.log = log
        self.source = source
        self.counts = counts

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        started = time.monotonic()
        record: dict[str, Any] = {
            "ts": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
            "source": self.source,
            "command": " ".join(sys.argv[1:])[:200],
            "method": request.method,
            "url": redact(request.url),
        }
        self.counts[self.source] += 1
        try:
            response = self.inner.handle_request(request)
        except Exception as e:
            record["error"] = type(e).__name__
            raise
        else:
            record["status"] = response.status_code
            record["bytes"] = int(response.headers.get("content-length", -1))
            return response
        finally:
            record["ms"] = round((time.monotonic() - started) * 1000)
            self._write(record)

    def close(self) -> None:
        self.inner.close()

    def _write(self, record: dict[str, Any]) -> None:
        self.log.parent.mkdir(parents=True, exist_ok=True)
        with self.log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def redact(url: httpx.URL) -> str:
    """URL without user info, with secret-looking query values masked."""
    clean = url.copy_with(userinfo=b"")
    if not clean.query:
        return str(clean)
    params = [(k, "***" if _SECRET.search(k) else v) for k, v in clean.params.multi_items()]
    return str(clean.copy_with(params=params))


def client(
    source: str,
    log: Path,
    counts: Counter[str] | None = None,
    *,
    transport: httpx.BaseTransport | None = None,
) -> httpx.Client:
    """An HTTP client for one external source; `counts` tallies requests per source."""
    transport = transport or httpx.HTTPTransport(limits=httpx.Limits(keepalive_expiry=KEEPALIVE_S))
    audit = AuditTransport(transport, log, source, Counter() if counts is None else counts)
    return httpx.Client(transport=audit, headers={"User-Agent": USER_AGENT})
