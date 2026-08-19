"""Lever board adapter."""
import datetime as _dt

from .base import BoardError, Job, fetch_json


class Lever:
    name = "lever"
    slug_help = "the path segment in jobs.lever.co/<slug>"

    def fetch(self, slug: str, *, opener=None) -> list[Job]:
        url = f"https://api.lever.co/v0/postings/{slug}?mode=json"
        data = fetch_json(url, opener=opener)
        if not isinstance(data, list):
            raise BoardError(
                f"lever returned an unexpected shape for '{slug}'. "
                "Record it in docs/boards.md and open an issue."
            )
        if not data:
            raise BoardError(f"lever board '{slug}' lists no open roles.")
        return [self._to_job(p) for p in data]

    @staticmethod
    def _to_job(p: dict) -> Job:
        cats = p.get("categories") or {}
        created = p.get("createdAt")
        posted = ""
        if created:
            posted = _dt.datetime.fromtimestamp(
                created / 1000, _dt.timezone.utc).date().isoformat()
        all_locs = cats.get("allLocations")
        if isinstance(all_locs, list) and all_locs:
            locations = [l for l in all_locs if l]
        else:
            loc = cats.get("location") or ""
            locations = [loc] if loc else []
        return Job(
            id=str(p["id"]),
            title=p.get("text", ""),
            department=cats.get("team", ""),
            locations=locations,
            url=p.get("hostedUrl", ""),
            posted=posted,
            updated=posted,
            description_html=p.get("description") or "",
        )
