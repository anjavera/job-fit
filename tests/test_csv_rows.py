import pytest
from jobfit.boards.base import Job
from jobfit.normalize import to_rows, write_csv


def _job(**kw):
    base = dict(id="1", title="Support Engineer", department="Support",
                locations=["San Francisco, CA"], url="http://x",
                posted="2026-01-05", updated="2026-02-01",
                description_html="<p>Help users.</p>")
    base.update(kw)
    return Job(**base)


def test_row_carries_plain_text_description():
    rows = to_rows([_job()], ["US"])
    assert rows[0]["description"] == "Help users."


def test_region_eligibility_marked_from_locations():
    assert to_rows([_job()], ["US"])[0]["region_eligible"] == "yes"
    assert to_rows([_job(locations=["London, UK"])], ["US"])[0]["region_eligible"] == "no"


def test_locations_are_joined_for_the_csv_cell():
    rows = to_rows([_job(locations=["San Francisco, CA", "Seattle, WA"])], ["US"])
    assert rows[0]["locations"] == "San Francisco, CA | Seattle, WA"


def test_write_csv_rejects_a_row_count_mismatch(tmp_path):
    rows = to_rows([_job()], ["US"])
    with pytest.raises(ValueError) as e:
        write_csv(rows, tmp_path / "out.csv", expected=2)
    assert "1" in str(e.value) and "2" in str(e.value)


def test_write_csv_returns_row_count_on_match(tmp_path):
    rows = to_rows([_job()], ["US"])
    assert write_csv(rows, tmp_path / "out.csv", expected=1) == 1
