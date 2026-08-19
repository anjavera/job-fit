"""Turn provider HTML into plain text, and Job records into CSV rows."""
import csv
import html
import re
import unicodedata
from pathlib import Path

from .boards.base import Job

_DROP = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.S | re.I)
_LI = re.compile(r"<li[^>]*>", re.I)
_BLOCK = re.compile(r"<(br|/p|/div|/h[1-6]|/li|/tr)[^>]*>", re.I)
_TAG = re.compile(r"<[^>]+>")
_SPACES = re.compile(r"[ \t\xa0]+")
_BLANKS = re.compile(r"\n\s*\n+")


def strip_html(raw: str | None) -> str:
    """Collapse provider HTML to readable plain text."""
    if not raw:
        return ""
    text = _DROP.sub(" ", raw)
    text = _LI.sub("\n- ", text)
    text = _BLOCK.sub("\n", text)
    text = _TAG.sub(" ", text)
    text = html.unescape(text)
    text = unicodedata.normalize("NFKC", text)
    text = _SPACES.sub(" ", text)
    text = _BLANKS.sub("\n", text)
    return "\n".join(line.strip() for line in text.split("\n")).strip()


CSV_FIELDS = ["id", "title", "department", "locations", "region_eligible",
              "posted", "updated", "url", "description"]

# The region token itself (e.g. "US") is always matched in addition to any
# hints listed below for it -- a board that spells the country name instead
# of a state ("Remote - US") must still match --regions US. Matching is
# deliberately case-sensitive: two-letter tokens like "US" and "UK" would
# otherwise collide with ordinary lowercase words (Australia, Austin,
# Belarus, Houston, Prussia, Russia, Jerusalem all contain "us").
_REGION_HINTS = {
    "US": ("CA", "NY", "WA", "DC", "TX", "MA", "United States", "USA", "Remote-Friendly"),
    "UK": ("UK", "United Kingdom", "London"),
    "EU": ("Germany", "France", "Ireland", "IE", "Netherlands", "Spain"),
}


def _eligible(locations: list[str], regions: list[str]) -> bool:
    hints = tuple(h for r in regions for h in (r, *_REGION_HINTS.get(r, ())))
    return any(h in loc for loc in locations for h in hints)


def to_rows(jobs: list[Job], regions: list[str]) -> list[dict]:
    """Flatten Job records into CSV-ready dicts."""
    return [{
        "id": j.id,
        "title": j.title,
        "department": j.department,
        "locations": " | ".join(j.locations),
        "region_eligible": "yes" if _eligible(j.locations, regions) else "no",
        "posted": j.posted,
        "updated": j.updated,
        "url": j.url,
        "description": strip_html(j.description_html),
    } for j in jobs]


def write_csv(rows: list[dict], path, expected: int) -> int:
    """Write rows, refusing to write a count that disagrees with the source."""
    if len(rows) != expected:
        raise ValueError(
            f"row count mismatch: built {len(rows)} rows from {expected} source "
            "requisitions. Refusing to write a silently truncated CSV."
        )
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)
