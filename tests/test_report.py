import pytest
from jobfit.render.report import render_report
from jobfit.scoring import RUBRIC_VERSION, ScoreError


def _entry(family, dims, path="a concrete step"):
    return {"family": family, "regate": None, "dimensions": dims,
            "why": f"why {family}", "path": path}


REACH = {"hard_requirements": 30, "skill_overlap": 55,
         "credential_gap": 25, "logistics": 85}          # 42
LONG = {"hard_requirements": 12, "skill_overlap": 20,
        "credential_gap": 25, "logistics": 85}           # 24


def _doc():
    return {"profile": "profiles/example.md", "board": "acme",
            "fetched": "2026-08-18", "rubric_version": RUBRIC_VERSION,
            "scores": [_entry("Reach Role", REACH), _entry("Long Role", LONG)]}


def test_report_lists_every_family_by_default():
    out = render_report(_doc())
    assert "Reach Role" in out and "Long Role" in out


def test_min_band_reach_hides_long_shots():
    out = render_report(_doc(), min_band="reach")
    assert "Reach Role" in out and "Long Role" not in out


def test_scores_are_rendered_highest_first():
    out = render_report(_doc())
    assert out.index("Reach Role") < out.index("Long Role")


def test_every_rendered_family_shows_its_path():
    assert "a concrete step" in render_report(_doc())


def test_render_refuses_an_invalid_document():
    doc = _doc()
    doc["scores"][0]["path"] = ""
    with pytest.raises(ScoreError):
        render_report(doc)


def test_unknown_min_band_is_rejected():
    with pytest.raises(ValueError):
        render_report(_doc(), min_band="excellent")


GATED = [
    {"family": "Senior Engineer", "reasons": ["seniority-in-title"]},
    {"family": "Staff Engineer", "reasons": ["seniority-in-title"]},
    {"family": "Analyst", "reasons": ["clearance-required", "8+yrs-experience"]},
]


def test_footer_absent_when_no_gated_data_supplied():
    assert "What was screened out" not in render_report(_doc())


def test_footer_counts_each_reason_and_points_at_gated_json():
    out = render_report(_doc(), gated=GATED)
    assert "What was screened out" in out
    assert "3 role families" in out
    assert "`seniority-in-title` | 2" in out
    assert "`clearance-required` | 1" in out
    assert "`8+yrs-experience` | 1" in out
    assert "gated.json" in out


def test_footer_reasons_are_ordered_by_count_descending():
    out = render_report(_doc(), gated=GATED)
    assert out.index("`seniority-in-title`") < out.index("`clearance-required`")


def test_empty_gated_list_still_renders_the_footer():
    """An empty list is a real answer -- nothing was screened out -- and
    differs from None, which means the caller had no gate data at all."""
    out = render_report(_doc(), gated=[])
    assert "What was screened out" in out and "0 role families" in out


def test_report_discloses_what_min_band_hid():
    out = render_report(_doc(), min_band="reach")
    assert "Showing 1 of 2 scored families" in out
    assert "`--min-band reach` hides 1" in out


def test_report_renders_the_regate_reason():
    doc = _doc()
    doc["scores"][0]["regate"] = "frontier-depth: needs published research"
    out = render_report(doc)
    assert "**Re-gated:** frontier-depth: needs published research" in out
