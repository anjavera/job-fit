from jobfit.cache import score_key, ScoreCache
from jobfit.scoring import RUBRIC_VERSION


def test_same_text_and_version_produce_the_same_key():
    assert score_key("hello", 1) == score_key("hello", 1)


def test_changed_description_misses():
    assert score_key("hello", 1) != score_key("hello!", 1)


def test_changed_rubric_version_misses():
    assert score_key("hello", 1) != score_key("hello", 2)


def test_roundtrip(tmp_path):
    cache = ScoreCache(tmp_path)
    key = score_key("desc", RUBRIC_VERSION)
    assert cache.get(key) is None
    cache.put(key, {"family": "X", "dimensions": {}})
    assert cache.get(key)["family"] == "X"


def test_corrupt_entry_is_treated_as_a_miss(tmp_path):
    cache = ScoreCache(tmp_path)
    key = score_key("desc", RUBRIC_VERSION)
    (tmp_path / f"{key}.json").write_text("{not json")
    assert cache.get(key) is None
