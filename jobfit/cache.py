"""Exact-match score reuse.

Keyed on a hash of the description text plus the rubric version, so any edit
to a listing or bump to the rubric misses. There is no staleness window and
no heuristic about whether a requisition "meaningfully" changed.
"""
import hashlib
import json
from pathlib import Path


def score_key(description: str, rubric_version: int) -> str:
    payload = f"v{rubric_version}\n{description}".encode()
    return hashlib.sha256(payload).hexdigest()[:32]


class ScoreCache:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        return self.root / f"{key}.json"

    def get(self, key: str) -> dict | None:
        path = self._path(key)
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None  # a corrupt entry is a miss, never a crash

    def put(self, key: str, value: dict) -> None:
        self._path(key).write_text(json.dumps(value), encoding="utf-8")
