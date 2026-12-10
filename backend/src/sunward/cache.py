"""Small file cache for JSON documents, keyed by content hash."""

import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any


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

    def prune(self, namespace: str, keep: str) -> int:
        """Remove every entry and sub-namespace of `namespace` except `keep`; returns the count."""
        removed = 0
        directory = self.directory / namespace
        if not directory.is_dir():
            return 0
        for child in directory.iterdir():
            if child.name == keep:
                continue
            if child.is_dir() and not child.is_symlink():
                shutil.rmtree(child)
            else:
                child.unlink()
            removed += 1
        return removed
