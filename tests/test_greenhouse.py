# tests/test_greenhouse.py
import json
from pathlib import Path
import pytest
from jobfit.boards.base import BoardError
from jobfit.boards.greenhouse import Greenhouse

FIXTURE = Path(__file__).parent / "fixtures" / "greenhouse.json"


def _opener(payload):
    def open_(url, timeout):
        return json.dumps(payload).encode()
    return open_


def test_fetch_maps_every_job():
    payload = json.loads(FIXTURE.read_text())
    jobs = Greenhouse().fetch("acme", opener=_opener(payload))
    assert len(jobs) == 2
    assert jobs[0].id == "1"
    assert jobs[0].title == "Support Engineer"
    assert jobs[0].department == "Support"
    assert jobs[0].locations == ["San Francisco, CA", "New York City, NY"]
    assert jobs[0].posted == "2026-01-05"


def test_missing_department_becomes_empty_string():
    payload = json.loads(FIXTURE.read_text())
    jobs = Greenhouse().fetch("acme", opener=_opener(payload))
    assert jobs[1].department == ""


def test_empty_board_raises():
    with pytest.raises(BoardError) as e:
        Greenhouse().fetch("acme", opener=_opener({"jobs": []}))
    assert "no open roles" in str(e.value)


def test_unexpected_shape_points_at_boards_doc():
    with pytest.raises(BoardError) as e:
        Greenhouse().fetch("acme", opener=_opener({"nope": 1}))
    assert "docs/boards.md" in str(e.value)
