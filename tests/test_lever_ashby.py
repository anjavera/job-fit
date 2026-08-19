import json
from pathlib import Path
import pytest
from jobfit.boards.base import BoardError
from jobfit.boards.lever import Lever
from jobfit.boards.ashby import Ashby

FIX = Path(__file__).parent / "fixtures"


def _opener(payload):
    def open_(url, timeout):
        return json.dumps(payload).encode()
    return open_


def test_lever_maps_a_posting():
    jobs = Lever().fetch("acme", opener=_opener(json.loads((FIX / "lever.json").read_text())))
    assert jobs[0].id == "abc-1"
    assert jobs[0].title == "Support Engineer"
    assert jobs[0].department == "Support"
    assert jobs[0].locations == ["San Francisco, CA"]


def test_lever_empty_board_raises():
    with pytest.raises(BoardError):
        Lever().fetch("acme", opener=_opener([]))


def test_ashby_maps_a_posting():
    jobs = Ashby().fetch("acme", opener=_opener(json.loads((FIX / "ashby.json").read_text())))
    assert jobs[0].id == "j1"
    assert jobs[0].department == "Support"
    assert jobs[0].posted == "2026-01-05"


def test_ashby_unexpected_shape_points_at_boards_doc():
    with pytest.raises(BoardError) as e:
        Ashby().fetch("acme", opener=_opener({"nope": 1}))
    assert "docs/boards.md" in str(e.value)


def test_cli_registers_every_adapter():
    from jobfit.cli import ADAPTERS
    assert set(ADAPTERS) == {"greenhouse", "lever", "ashby"}
    for name, cls in ADAPTERS.items():
        assert cls().name == name
