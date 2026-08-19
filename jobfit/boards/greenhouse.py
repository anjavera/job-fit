"""Greenhouse board adapter."""
import re
from .base import BoardError, Job, fetch_json

_SPLIT = re.compile(r"\s*[|;]\s*")


class Greenhouse:
    name = "greenhouse"
    slug_help = "the path segment in job-boards.greenhouse.io/<slug>"

    def fetch(self, slug: str, *, opener=None) -> list[Job]:
        url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
        data = fetch_json(url, opener=opener)
        if not isinstance(data, dict) or "jobs" not in data:
            raise BoardError(
                f"greenhouse returned an unexpected shape for '{slug}'. "
                "Record it in docs/boards.md and open an issue."
            )
        jobs = data["jobs"]
        if not jobs:
            raise BoardError(f"greenhouse board '{slug}' lists no open roles.")
        return [self._to_job(j) for j in jobs]

    @staticmethod
    def _to_job(j: dict) -> Job:
        depts = j.get("departments") or []
        loc = (j.get("location") or {}).get("name", "")
        return Job(
            id=str(j["id"]),
            title=j["title"],
            department=depts[0]["name"] if depts else "",
            locations=[p for p in _SPLIT.split(loc) if p],
            url=j.get("absolute_url", ""),
            posted=(j.get("first_published") or "")[:10],
            updated=(j.get("updated_at") or "")[:10],
            description_html=j.get("content") or "",
        )
