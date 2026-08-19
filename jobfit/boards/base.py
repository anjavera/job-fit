"""The shared Job record and HTTP helper every adapter builds on."""
import json
import time
import urllib.request
from dataclasses import dataclass, field


class BoardError(Exception):
    """A board could not be fetched or did not return the expected shape."""


@dataclass(frozen=True)
class Job:
    id: str
    title: str
    department: str
    locations: list[str] = field(default_factory=list)
    url: str = ""
    posted: str = ""
    updated: str = ""
    description_html: str = ""


def _default_opener(url: str, timeout: int) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "job-fit/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_json(url: str, *, retries: int = 3, timeout: int = 60, opener=None) -> object:
    """GET a URL and parse JSON, retrying transient failures with backoff.

    A response that is reached but fails to parse as JSON is a permanent,
    deterministic failure (e.g. the board's API returned an HTML error page
    or changed its contract) and is raised immediately rather than retried.
    """
    opener = opener or _default_opener
    last: Exception | None = None
    for attempt in range(retries):
        try:
            raw = opener(url, timeout)
        except Exception as exc:  # noqa: BLE001 - retried, then re-raised as BoardError
            last = exc
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
            continue
        try:
            return json.loads(raw)
        except Exception as exc:  # noqa: BLE001 - not retried, distinct BoardError
            raise BoardError(
                f"reached {url} but could not parse response as JSON: {exc}"
            ) from exc
    raise BoardError(f"could not fetch {url} after {retries} attempts: {last}")
