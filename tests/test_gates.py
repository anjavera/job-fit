from jobfit.gates import evaluate, min_years, YEARS_THRESHOLD


def test_seniority_token_in_title_gates():
    r = evaluate("Senior Data Scientist", "", True)
    assert not r.passed and "seniority-in-title" in r.reasons


def test_roman_numeral_seniority_gates():
    assert "seniority-in-title" in evaluate("Engineer III", "", True).reasons


def test_years_at_or_above_threshold_gates():
    r = evaluate("Support Engineer", "We want 5+ years of experience.", True)
    assert f"{YEARS_THRESHOLD}+yrs-experience" not in r.reasons
    assert "5+yrs-experience" in r.reasons


def test_years_below_threshold_does_not_gate():
    assert evaluate("Support Engineer", "1+ years of experience.", True).passed


def test_clearance_gates():
    assert "clearance-required" in evaluate("Analyst", "TS/SCI required.", True).reasons


def test_doctorate_gates():
    assert "doctorate-required" in evaluate("Scientist", "PhD preferred.", True).reasons


def test_region_ineligible_gates():
    assert "region-ineligible" in evaluate("Engineer", "", False).reasons


def test_clean_role_passes_with_no_reasons():
    r = evaluate("Support Engineer", "Help users.", True)
    assert r.passed and r.reasons == []


# --- documented limitations, asserted so they stay visible ---

def test_known_limitation_smallest_year_number_wins():
    """'1-2 years' inside a listing wanting '5-8 years' passes the gate.

    Documented in the spec. The model's re-gate step catches it; this test
    exists so the behavior is visible rather than surprising.
    """
    text = "5-8 years in insider risk. At least 1-2 years private sector."
    assert min_years(text) == 1
    assert evaluate("Insider Risk Investigator", text, True).passed


def test_known_limitation_no_stated_years_passes_regardless_of_seniority():
    """A frontier research role stating no year count is not gated here."""
    assert evaluate("Research Engineer", "Train large models.", True).passed


def test_parenthetical_seniority_token_gates():
    """`_SENIORITY` must see the requisition's raw title.

    `normalize_title` strips parentheticals to build the family key, so a
    gate fed the key would never see the token in "Engineer (Senior)".
    """
    assert "seniority-in-title" in evaluate("Engineer (Senior)", "", True).reasons
    assert "seniority-in-title" in evaluate("Analyst (Lead)", "", True).reasons


def test_no_location_listed_is_distinct_from_region_ineligible():
    r = evaluate("Engineer", "", False, has_location=False)
    assert "no-location-listed" in r.reasons
    assert "region-ineligible" not in r.reasons


def test_region_ineligible_still_fires_when_a_location_is_listed():
    r = evaluate("Engineer", "", False, has_location=True)
    assert r.reasons == ["region-ineligible"]
