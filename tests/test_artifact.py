import re
import pytest
from jobfit.render.artifact import render_artifact
from jobfit.scoring import RUBRIC_VERSION

DIMS = {"hard_requirements": 30, "skill_overlap": 55,
        "credential_gap": 25, "logistics": 85}


def _doc(why="why text", path="a concrete step"):
    return {"profile": "profiles/example.md", "board": "acme",
            "fetched": "2026-08-18", "rubric_version": RUBRIC_VERSION,
            "scores": [{"family": "Reach Role", "regate": None,
                        "dimensions": DIMS, "why": why, "path": path}]}


def test_output_has_a_title_and_the_family():
    out = render_artifact(_doc())
    assert "<title>" in out and "Reach Role" in out


def test_no_external_resources_are_referenced():
    out = render_artifact(_doc())
    assert "http://" not in out.replace("http://www.w3.org", "")
    assert "https://" not in out
    assert "<link" not in out and "<script src" not in out


def test_content_is_html_escaped():
    out = render_artifact(_doc(why="5 > 3 & <b>bold</b>"))
    assert "&lt;b&gt;" in out and "<b>bold</b>" not in out


def test_every_dark_token_is_also_defined_on_bare_root():
    out = render_artifact(_doc())
    css = out.split("<style>")[1].split("</style>")[0]
    base = set(re.findall(r"(--[\w-]+):", re.search(r":root \{(.*?)\}", css, re.S).group(1)))
    dark = set()
    for blk in re.findall(r'(?:@media[^{]*\{[^{]*\{|:root\[data-theme="dark"\] \{)(.*?)\n\s*\}', css, re.S):
        dark |= set(re.findall(r"(--[\w-]+):", blk))
    assert not (dark - base), f"tokens missing from :root: {dark - base}"


def test_body_paints_its_own_background():
    css = render_artifact(_doc()).split("<style>")[1]
    assert re.search(r"body \{[^}]*background:\s*var\(--bg\)", css)


def test_min_band_filters_and_discloses_what_it_hid():
    """Absence alone is not the contract -- the artifact must say it hid one.

    The artifact is the surface that gets shared, so a recipient who cannot
    see that families were withheld has been handed a partial answer that
    reads like a complete one.
    """
    doc = _doc()
    doc["scores"][0]["dimensions"] = {"hard_requirements": 5, "skill_overlap": 5,
                                      "credential_gap": 5, "logistics": 5}
    out = render_artifact(doc, min_band="reach")
    assert "Reach Role" not in out
    assert "Showing 0 of 1 scored families" in out
    assert "--min-band reach" in out
    assert "hides 1" in out


def test_no_hidden_note_when_nothing_is_hidden():
    assert "Showing" not in render_artifact(_doc())


def test_artifact_renders_the_regate_reason():
    doc = _doc()
    doc["scores"][0]["regate"] = "frontier-depth: needs published research"
    out = render_artifact(doc)
    assert "Re-gated" in out
    assert "frontier-depth: needs published research" in out


def test_artifact_omits_the_regate_block_when_regate_is_null():
    assert "Re-gated" not in render_artifact(_doc())


def test_artifact_escapes_the_regate_reason():
    doc = _doc()
    doc["scores"][0]["regate"] = "<b>no</b>"
    assert "<b>no</b>" not in render_artifact(doc)


GATED_A = [
    {"family": "Senior Engineer", "reasons": ["seniority-in-title"]},
    {"family": "Staff Engineer", "reasons": ["seniority-in-title"]},
    {"family": "Analyst", "reasons": ["clearance-required", "8+yrs-experience"]},
]


def test_artifact_omits_the_footer_without_gate_data():
    assert "What was screened out" not in render_artifact(_doc())


def test_artifact_footer_counts_reasons_and_points_at_gated_json():
    out = render_artifact(_doc(), gated=GATED_A)
    assert "What was screened out" in out
    assert "3 role families" in out
    assert "<code>seniority-in-title</code></td><td>2</td>" in out
    assert "gated.json" in out


def test_artifact_footer_orders_reasons_by_count_descending():
    out = render_artifact(_doc(), gated=GATED_A)
    assert out.index("seniority-in-title") < out.index("clearance-required")


def test_artifact_empty_gated_list_still_renders_the_footer():
    out = render_artifact(_doc(), gated=[])
    assert "What was screened out" in out and "0 role families" in out


def test_artifact_and_report_disclose_the_same_reason_counts():
    """One helper feeds both, so the two surfaces cannot disagree."""
    from jobfit.render.report import render_report
    art = render_artifact(_doc(), gated=GATED_A)
    rep = render_report(_doc(), gated=GATED_A)
    for reason, n in [("seniority-in-title", 2), ("clearance-required", 1),
                      ("8+yrs-experience", 1)]:
        assert f"<code>{reason}</code></td><td>{n}</td>" in art
        assert f"| `{reason}` | {n} |" in rep


def test_reason_counts_is_empty_for_records_without_reasons():
    from jobfit.render import reason_counts
    assert reason_counts([{"family": "X"}]) == []
