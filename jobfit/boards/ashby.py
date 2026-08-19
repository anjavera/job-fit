"""Ashby board adapter."""
from .base import BoardError, Job, fetch_json


class Ashby:
    name = "ashby"
    slug_help = "the path segment in jobs.ashbyhq.com/<slug>"

    def fetch(self, slug: str, *, opener=None) -> list[Job]:
        url = f"https://api.ashbyhq.com/posting-api/job-board/{slug}"
        data = fetch_json(url, opener=opener)
        if not isinstance(data, dict) or "jobs" not in data:
            raise BoardError(
                f"ashby returned an unexpected shape for '{slug}'. "
                "Record it in docs/boards.md and open an issue."
            )
        if not data["jobs"]:
            raise BoardError(f"ashby board '{slug}' lists no open roles.")
        return [self._to_job(j) for j in data["jobs"]]

    @staticmethod
    def _to_job(j: dict) -> Job:
        loc = j.get("location") or ""
        locations = [loc] if loc else []
        for extra in (j.get("secondaryLocations") or []):
            extra_loc = (extra or {}).get("location") or ""
            if extra_loc:
                locations.append(extra_loc)
        return Job(
            id=str(j["id"]),
            title=j.get("title", ""),
            department=j.get("department", ""),
            locations=locations,
            url=j.get("jobUrl", ""),
            posted=(j.get("publishedAt") or "")[:10],
            updated=(j.get("publishedAt") or "")[:10],
            description_html=j.get("descriptionHtml") or "",
        )
