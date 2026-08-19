import argparse
import csv
import json
import pytest
from jobfit.cli import main
from jobfit.normalize import CSV_FIELDS
from jobfit.scoring import RUBRIC_VERSION

DIMS = {"hard_requirements": 30, "skill_overlap": 55,
        "credential_gap": 25, "logistics": 85}


def _scores(tmp_path):
    doc = {"profile": "profiles/example.md", "board": "acme",
           "fetched": "2026-08-18", "rubric_version": RUBRIC_VERSION,
           "scores": [{"family": "Reach Role", "regate": None, "dimensions": DIMS,
                       "why": "why", "path": "step"}]}
    path = tmp_path / "scores.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def test_render_writes_both_outputs(tmp_path):
    code = main(["render", "--scores", str(_scores(tmp_path)),
                 "--out", str(tmp_path)])
    assert code == 0
    assert (tmp_path / "report.md").exists()
    assert (tmp_path / "artifact.html").exists()


def test_render_prints_the_disclaimer(tmp_path, capsys):
    main(["render", "--scores", str(_scores(tmp_path)), "--out", str(tmp_path)])
    assert "not a hiring signal" in capsys.readouterr().out


def test_disclaimer_is_not_all_caps(tmp_path, capsys):
    main(["render", "--scores", str(_scores(tmp_path)), "--out", str(tmp_path)])
    line = [l for l in capsys.readouterr().out.splitlines() if "hiring signal" in l][0]
    assert not line.isupper()


def test_bad_min_band_exits_non_zero(tmp_path):
    assert main(["render", "--scores", str(_scores(tmp_path)),
                 "--out", str(tmp_path), "--min-band", "excellent"]) != 0


# --- fetch ---------------------------------------------------------------

def test_unknown_provider_returns_two_and_names_the_known_boards(capsys, tmp_path):
    """Exercised directly: `monster` is no longer in argparse `choices`.

    `--help` must not advertise a board that does not exist, so this branch
    is reached through `_fetch` rather than through the parser.
    """
    from jobfit.cli import _fetch
    args = argparse.Namespace(provider="monster", slug="acme", regions="US",
                              out=str(tmp_path))
    assert _fetch(args) == 2
    err = capsys.readouterr().err
    assert "monster" in err and "greenhouse" in err


def test_help_does_not_advertise_a_board_that_does_not_exist(capsys):
    main(["fetch", "--help"])
    out = capsys.readouterr().out
    assert "greenhouse" in out and "monster" not in out


def test_fetch_writes_csv_and_raw_and_parses_regions(tmp_path, monkeypatch, capsys):
    from jobfit import cli
    from jobfit.boards.base import Job

    class Fake:
        name = "greenhouse"

        def fetch(self, slug, *, opener=None):
            return [Job(id="1", title="Support Engineer", department="Support",
                        locations=["Berlin, Germany"], url="https://x/1",
                        posted="2026-01-01", updated="2026-01-01",
                        description_html="<p>Help users.</p>")]

    monkeypatch.setitem(cli.ADAPTERS, "greenhouse", Fake)
    code = main(["fetch", "--provider", "greenhouse", "--slug", "acme",
                 "--regions", " EU , US ", "--out", str(tmp_path)])
    assert code == 0
    rows = list(csv.DictReader((tmp_path / "jobs.csv").open(encoding="utf-8")))
    assert len(rows) == 1
    # " EU , US " must be stripped into ["EU", "US"]; Germany is an EU hint.
    assert rows[0]["region_eligible"] == "yes"
    assert rows[0]["description"] == "Help users."
    assert json.loads((tmp_path / "raw.json").read_text(encoding="utf-8"))[0]["id"] == "1"
    assert "fetched 1 requisitions" in capsys.readouterr().out


def test_fetch_regions_parsing_marks_ineligible_when_nothing_matches(tmp_path, monkeypatch):
    from jobfit import cli
    from jobfit.boards.base import Job

    class Fake:
        name = "greenhouse"

        def fetch(self, slug, *, opener=None):
            return [Job(id="1", title="Engineer", department="Eng",
                        locations=["Tokyo, Japan"], url="https://x/1",
                        posted="", updated="", description_html="")]

    monkeypatch.setitem(cli.ADAPTERS, "greenhouse", Fake)
    main(["fetch", "--provider", "greenhouse", "--slug", "acme",
          "--regions", "US", "--out", str(tmp_path)])
    rows = list(csv.DictReader((tmp_path / "jobs.csv").open(encoding="utf-8")))
    assert rows[0]["region_eligible"] == "no"


# --- gate ----------------------------------------------------------------

def _write_csv(tmp_path, rows):
    path = tmp_path / "jobs.csv"
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        w.writeheader()
        for i, row in enumerate(rows):
            full = {f: "" for f in CSV_FIELDS}
            full.update({"id": str(i), "department": "Eng",
                         "locations": "San Francisco, CA",
                         "region_eligible": "yes"})
            full.update(row)
            w.writerow(full)
    return path


def _gate_outputs(tmp_path, rows):
    csv_path = _write_csv(tmp_path, rows)
    assert main(["gate", "--csv", str(csv_path), "--out", str(tmp_path)]) == 0
    return (json.loads((tmp_path / "survivors.json").read_text(encoding="utf-8")),
            json.loads((tmp_path / "gated.json").read_text(encoding="utf-8")))


def test_gate_family_survives_when_any_requisition_passes(tmp_path):
    """A mixed family must not be gated on its first requisition alone.

    "Engineer (Backend)" and "Engineer (Frontend)" collapse to one family.
    If the backend posting demands a PhD, the entry-level frontend role would
    otherwise vanish from survivors.json and gated.json both.
    """
    survivors, gated = _gate_outputs(tmp_path, [
        {"title": "Engineer (Backend)", "description": "Requires PhD in physics.",
         "url": "https://x/backend"},
        {"title": "Engineer (Frontend)", "description": "Entry-level React role.",
         "url": "https://x/frontend"},
    ])
    assert gated == []
    assert len(survivors) == 1
    assert survivors[0]["family"] == "Engineer"
    assert survivors[0]["reqs"] == 2
    # the record carries the PASSING requisition, not merely the first one
    assert survivors[0]["url"] == "https://x/frontend"
    assert survivors[0]["description"] == "Entry-level React role."
    assert survivors[0]["reasons"] == []


def test_gate_family_gated_only_when_every_requisition_gates(tmp_path):
    survivors, gated = _gate_outputs(tmp_path, [
        {"title": "Engineer (Backend)", "description": "Requires PhD in physics.",
         "url": "https://x/backend"},
        {"title": "Engineer (Platform)", "description": "TS/SCI clearance required.",
         "url": "https://x/platform"},
    ])
    assert survivors == []
    assert len(gated) == 1
    # ordered, de-duplicated union across the family's requisitions
    assert gated[0]["reasons"] == ["doctorate-required", "clearance-required"]
    # every requisition gated, so the record falls back to the first
    assert gated[0]["url"] == "https://x/backend"


def test_gate_union_of_reasons_is_deduplicated(tmp_path):
    _, gated = _gate_outputs(tmp_path, [
        {"title": "Senior Engineer (SF)", "description": "PhD required."},
        {"title": "Senior Engineer (NY)", "description": "PhD required."},
    ])
    assert gated[0]["reasons"] == ["seniority-in-title", "doctorate-required"]


def test_gate_uses_each_requisitions_own_raw_title(tmp_path):
    """The seniority regex sees "Engineer (Senior)", not the family key."""
    survivors, gated = _gate_outputs(tmp_path, [
        {"title": "Engineer (Senior)", "description": "Build things."},
    ])
    assert survivors == []
    assert gated[0]["family"] == "Engineer"
    assert gated[0]["reasons"] == ["seniority-in-title"]


def test_gate_uses_each_requisitions_own_region_eligibility(tmp_path):
    survivors, gated = _gate_outputs(tmp_path, [
        {"title": "Engineer (Berlin)", "description": "Build things.",
         "locations": "Berlin, Germany", "region_eligible": "no",
         "url": "https://x/berlin"},
        {"title": "Engineer (SF)", "description": "Build things.",
         "region_eligible": "yes", "url": "https://x/sf"},
    ])
    assert gated == [] and survivors[0]["url"] == "https://x/sf"


def test_gate_reports_a_missing_location_distinctly(tmp_path):
    _, gated = _gate_outputs(tmp_path, [
        {"title": "Engineer", "description": "Build things.",
         "locations": "", "region_eligible": "no"},
    ])
    assert gated[0]["reasons"] == ["no-location-listed"]


def test_gate_prints_the_family_counts(tmp_path, capsys):
    _gate_outputs(tmp_path, [
        {"title": "Engineer", "description": "Build things."},
        {"title": "Senior Engineer", "description": "Build things."},
    ])
    out = capsys.readouterr().out
    assert "2 families: 1 survived, 1 gated" in out
    assert "not obviously closed" in out
