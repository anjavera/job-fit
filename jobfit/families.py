"""Collapse requisitions into title families.

The same role is posted once per city; scoring each copy is redundant work
with no extra signal, so scoring happens once per family.
"""
import re
from collections import defaultdict

from .boards.base import Job

_SUFFIX = re.compile(r"\s*[\(\[].*?[\)\]]\s*")
_WS = re.compile(r"\s+")


def normalize_title(title: str) -> str:
    """Strip parenthetical and bracketed qualifiers, collapse whitespace."""
    return _WS.sub(" ", _SUFFIX.sub(" ", title)).strip()


def collapse(jobs: list[Job]) -> dict[str, list[Job]]:
    """Group jobs by normalized title, preserving encounter order."""
    families: dict[str, list[Job]] = defaultdict(list)
    for job in jobs:
        families[normalize_title(job.title)].append(job)
    return dict(families)
