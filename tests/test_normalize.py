from jobfit.normalize import strip_html


def test_list_items_become_dash_lines():
    assert strip_html("<ul><li>One</li><li>Two</li></ul>") == "- One\n- Two"


def test_entities_are_unescaped():
    assert strip_html("<p>Fraud &amp; Scams</p>") == "Fraud & Scams"


def test_nbsp_collapses_to_plain_space():
    assert strip_html("<p>a&nbsp;b</p>") == "a b"


def test_script_and_style_are_dropped():
    assert strip_html("<p>keep</p><script>var x=1;</script>") == "keep"


def test_none_returns_empty_string():
    assert strip_html(None) == ""


def test_blank_lines_collapse():
    assert strip_html("<p>a</p><p></p><p>b</p>") == "a\nb"


def test_escaped_tags_stay_literal_text():
    assert strip_html("<p>&lt;b&gt;bold&lt;/b&gt;</p>") == "<b>bold</b>"


from jobfit.normalize import _eligible


def test_eligible_matches_bare_region_token():
    assert _eligible(["Remote - US"], ["US"]) is True


def test_eligible_still_matches_via_region_hint():
    assert _eligible(["San Francisco, CA"], ["US"]) is True


def test_eligible_falls_back_to_region_token_with_no_hints():
    assert _eligible(["Tokyo, Japan"], ["Japan"]) is True


def test_eligible_case_sensitivity_guards_against_future_lower():
    """Only the region token itself can decide these.

    "Austin, Texas" and "Australia" name no hint, so both must be
    ineligible -- but a future .lower() would match the bare token "US"
    inside "austin" and "australia" and quietly admit them. Asserting
    "Austin, TX" instead would prove nothing: the TX hint carries it.
    """
    assert _eligible(["Austin, Texas"], ["US"]) is False
    assert _eligible(["Australia"], ["US"]) is False
    assert _eligible(["Jerusalem"], ["US"]) is False
