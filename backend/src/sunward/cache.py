"""Small file cache for JSON documents, keyed by content hash."""

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any


def default_cache_dir() -> Path:
    return Path(os.environ.get("SUNWARD_CACHE_DIR") or Path.home() / ".cache" / "sunward")


def cache_key(parts: Any) -> str:
    canonical = json.dumps(parts, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()


class JsonCache:
    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def _path(self, namespace: str, key: str) -> Path:
        return self.directory / namespace / f"{key}.json"

    def get(self, namespace: str, key: str) -> bytes | None:
        """Raw bytes; callers validate them like any other untrusted input."""
        try:
            return self._path(namespace, key).read_bytes()
        except FileNotFoundError:
            return None

    def put(self, namespace: str, key: str, data: bytes) -> None:
        path = self._path(namespace, key)
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
            tmp.write(data)
        Path(tmp.name).replace(path)
