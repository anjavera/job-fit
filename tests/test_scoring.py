import pytest
from jobfit.scoring import (weighted, raw_weighted, band, validate,
                            ScoreError, RUBRIC_VERSION)

DIMS = {"hard_requirements": 30, "skill_overlap": 55,
        "credential_gap": 25, "logistics": 85}


def _doc(**over):
    entry = {"family": "Technical Specialist", "regate": None,
             "dimensions": DIMS, "why": "reasoning", "path": "a concrete step"}
    entry.update(over.pop("entry", {}))
    doc = {"profile": "profiles/example.md", "board": "acme",
           "fetched": "2026-08-18", "rubric_version": RUBRIC_VERSION,
           "scores": [entry]}
    doc.update(over)
    return doc


def test_weighted_matches_the_fixed_rubric():
    # .4*30 + .3*55 + .2*25 + .1*85 = 12 + 16.5 + 5 + 8.5 = 42
    assert weighted(DIMS) == 42


def test_band_boundaries():
    assert band(60) == "Worth applying now"
    assert band(59) == "Reach"
    assert band(35) == "Reach"
    assert band(34) == "Long shot"
    assert band(15) == "Long shot"
    assert band(14) == "Not viable now"


def test_valid_document_passes():
    validate(_doc())


def test_sub_60_family_without_a_path_is_rejected_by_name():
    with pytest.raises(ScoreError) as e:
        validate(_doc(entry={"path": "  "}))
    assert "Technical Specialist" in str(e.value)
    assert "path" in str(e.value)


def test_empty_why_is_rejected_by_name():
    with pytest.raises(ScoreError) as e:
        validate(_doc(entry={"why": ""}))
    assert "Technical Specialist" in str(e.value)


def test_missing_dimension_is_rejected_by_name():
    with pytest.raises(ScoreError) as e:
        validate(_doc(entry={"dimensions": {"hard_requirements": 30}}))
    assert "skill_overlap" in str(e.value)


def test_rubric_version_mismatch_is_rejected():
    with pytest.raises(ScoreError) as e:
        validate(_doc(rubric_version=99))
    assert "rubric_version" in str(e.value)


def test_scoring_60_or_above_may_omit_path():
    high = {"hard_requirements": 90, "skill_overlap": 90,
            "credential_gap": 90, "logistics": 90}
    validate(_doc(entry={"dimensions": high, "path": ""}))


def test_sub_threshold_family_at_the_rounding_edge_still_needs_a_path():
    """{60, 60, 60, 55} weights to exactly 59.5.

    `round` returns 60 (banker's rounding, and round-half-up gives 60 too),
    so comparing the rounded score would let a below-threshold family skip
    the mandatory next step at the exact band edge that rule protects.
    """
    edge = {"hard_requirements": 60, "skill_overlap": 60,
            "credential_gap": 60, "logistics": 55}
    assert raw_weighted(edge) == 59.5
    assert weighted(edge) == 60
    with pytest.raises(ScoreError) as e:
        validate(_doc(entry={"dimensions": edge, "path": ""}))
    assert "Technical Specialist" in str(e.value)
    assert "path" in str(e.value)


def test_the_rounding_edge_family_is_accepted_when_it_has_a_path():
    edge = {"hard_requirements": 60, "skill_overlap": 60,
            "credential_gap": 60, "logistics": 55}
    validate(_doc(entry={"dimensions": edge, "path": "a concrete step"}))


def test_a_non_numeric_dimension_raises_score_error_naming_the_family():
    with pytest.raises(ScoreError) as e:
        validate(_doc(entry={"dimensions": {**DIMS, "skill_overlap": "high"}}))
    assert "Technical Specialist" in str(e.value)
    assert "skill_overlap" in str(e.value)


def test_a_boolean_dimension_raises_score_error():
    with pytest.raises(ScoreError) as e:
        validate(_doc(entry={"dimensions": {**DIMS, "logistics": True}}))
    assert "logistics" in str(e.value)
