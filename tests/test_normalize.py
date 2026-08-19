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
