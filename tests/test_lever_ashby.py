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


def test_lever_multi_location_posting_uses_all_locations():
    jobs = Lever().fetch("acme", opener=_opener(json.loads((FIX / "lever.json").read_text())))
    assert jobs[1].id == "abc-2"
    assert jobs[1].locations == ["Spain", "Italy", "Germany"]


def test_lever_single_location_posting_stays_one_element():
    jobs = Lever().fetch("acme", opener=_opener(json.loads((FIX / "lever.json").read_text())))
    assert jobs[0].locations == ["San Francisco, CA"]


def test_lever_null_all_locations_does_not_raise():
    payload = [{
        "id": "abc-3", "text": "Recruiter",
        "categories": {"team": "Talent", "location": "Remote", "allLocations": None},
        "hostedUrl": "https://jobs.lever.co/acme/abc-3",
        "createdAt": 1767571200000,
        "description": "<p>Hire people.</p>", "lists": [],
    }]
    jobs = Lever().fetch("acme", opener=_opener(payload))
    assert jobs[0].locations == ["Remote"]


def test_lever_empty_all_locations_falls_back_to_the_single_location():
    """`allLocations: []` is present but carries nothing.

    The truthiness check has to cover this as well as `None`, or a posting
    with an empty list would end up with no locations at all and be gated
    as ineligible for a region it never named.
    """
    payload = [{
        "id": "abc-4", "text": "Recruiter",
        "categories": {"team": "Talent", "location": "Remote", "allLocations": []},
        "hostedUrl": "https://jobs.lever.co/acme/abc-4",
        "createdAt": 1767571200000,
        "description": "<p>Hire people.</p>", "lists": [],
    }]
    assert Lever().fetch("acme", opener=_opener(payload))[0].locations == ["Remote"]


def test_lever_all_locations_of_only_empty_strings_falls_back():
    payload = [{
        "id": "abc-5", "text": "Recruiter",
        "categories": {"team": "Talent", "location": "Remote",
                       "allLocations": ["Berlin", ""]},
        "hostedUrl": "https://jobs.lever.co/acme/abc-5",
        "createdAt": 1767571200000,
        "description": "<p>Hire people.</p>", "lists": [],
    }]
    assert Lever().fetch("acme", opener=_opener(payload))[0].locations == ["Berlin"]


def test_ashby_maps_a_posting():
    jobs = Ashby().fetch("acme", opener=_opener(json.loads((FIX / "ashby.json").read_text())))
    assert jobs[0].id == "j1"
    assert jobs[0].department == "Support"
    assert jobs[0].posted == "2026-01-05"


def test_ashby_multi_location_posting_appends_secondary_locations():
    jobs = Ashby().fetch("acme", opener=_opener(json.loads((FIX / "ashby.json").read_text())))
    assert jobs[1].id == "j2"
    assert jobs[1].locations == ["Remote - European Union", "Spain", "Italy", "Germany"]


def test_ashby_single_location_posting_stays_one_element():
    jobs = Ashby().fetch("acme", opener=_opener(json.loads((FIX / "ashby.json").read_text())))
    assert jobs[0].locations == ["San Francisco, CA"]


def test_ashby_missing_or_null_secondary_locations_does_not_raise():
    payload = {"jobs": [
        {"id": "j3", "title": "Recruiter", "department": "Talent",
         "location": "Remote", "secondaryLocations": None,
         "jobUrl": "https://jobs.ashbyhq.com/acme/j3",
         "publishedAt": "2026-01-07T00:00:00Z",
         "descriptionHtml": "<p>Hire people.</p>"},
        {"id": "j4", "title": "Recruiter II", "department": "Talent",
         "location": "Remote",
         "jobUrl": "https://jobs.ashbyhq.com/acme/j4",
         "publishedAt": "2026-01-07T00:00:00Z",
         "descriptionHtml": "<p>Hire more people.</p>"},
        {"id": "j5", "title": "Recruiter III", "department": "Talent",
         "location": "Remote", "secondaryLocations": [{"address": {}}],
         "jobUrl": "https://jobs.ashbyhq.com/acme/j5",
         "publishedAt": "2026-01-07T00:00:00Z",
         "descriptionHtml": "<p>Hire even more people.</p>"},
    ]}
    jobs = Ashby().fetch("acme", opener=_opener(payload))
    assert jobs[0].locations == ["Remote"]
    assert jobs[1].locations == ["Remote"]
    assert jobs[2].locations == ["Remote"]


def test_ashby_unexpected_shape_points_at_boards_doc():
    with pytest.raises(BoardError) as e:
        Ashby().fetch("acme", opener=_opener({"nope": 1}))
    assert "docs/boards.md" in str(e.value)


def test_cli_registers_every_adapter():
    from jobfit.cli import ADAPTERS
    assert set(ADAPTERS) == {"greenhouse", "lever", "ashby"}
    for name, cls in ADAPTERS.items():
        assert cls().name == name
