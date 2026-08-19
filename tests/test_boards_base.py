import json
import pytest
from jobfit.boards.base import Job, BoardError, fetch_json


def test_job_is_frozen():
    job = Job(id="1", title="Engineer", department="Eng", locations=["SF"],
              url="http://x", posted="2026-01-01", updated="2026-01-02",
              description_html="<p>hi</p>")
    with pytest.raises(Exception):
        job.title = "Other"


def test_fetch_json_retries_then_succeeds():
    calls = []

    def opener(url, timeout):
        calls.append(url)
        if len(calls) < 3:
            raise OSError("boom")
        return json.dumps({"ok": True}).encode()

    assert fetch_json("http://x", opener=opener) == {"ok": True}
    assert len(calls) == 3


def test_fetch_json_raises_board_error_after_exhausting_retries():
    def opener(url, timeout):
        raise OSError("boom")

    with pytest.raises(BoardError) as e:
        fetch_json("http://x", retries=2, opener=opener)
    assert "http://x" in str(e.value)


def test_fetch_json_raises_immediately_on_malformed_json():
    calls = []

    def opener(url, timeout):
        calls.append(url)
        return b"not json"

    with pytest.raises(BoardError) as e:
        fetch_json("http://x", opener=opener)
    assert len(calls) == 1
    assert "http://x" in str(e.value)
