from jobfit.boards.base import Job
from jobfit.families import normalize_title, collapse


def _job(title, jid="1"):
    return Job(id=jid, title=title, department="Eng")


def test_parenthetical_suffix_is_stripped():
    assert normalize_title("Research Engineer (Remote)") == "Research Engineer"


def test_bracketed_suffix_is_stripped():
    assert normalize_title("Data Scientist [Contract]") == "Data Scientist"


def test_internal_whitespace_collapses():
    assert normalize_title("Support   Engineer") == "Support Engineer"


def test_same_title_across_cities_collapses_to_one_family():
    fams = collapse([_job("Support Engineer", "1"), _job("Support Engineer", "2")])
    assert list(fams) == ["Support Engineer"]
    assert len(fams["Support Engineer"]) == 2


def test_distinct_titles_stay_separate():
    fams = collapse([_job("Support Engineer", "1"), _job("Data Scientist", "2")])
    assert len(fams) == 2
