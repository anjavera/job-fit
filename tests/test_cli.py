import json
import pytest
from jobfit.cli import main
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


def test_unknown_provider_exits_non_zero(tmp_path, capsys):
    assert main(["fetch", "--provider", "monster", "--slug", "acme",
                 "--out", str(tmp_path)]) != 0
    assert "monster" in capsys.readouterr().err


def test_bad_min_band_exits_non_zero(tmp_path):
    assert main(["render", "--scores", str(_scores(tmp_path)),
                 "--out", str(tmp_path), "--min-band", "excellent"]) != 0
