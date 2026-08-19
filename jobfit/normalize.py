"""Turn provider HTML into plain text, and Job records into CSV rows."""
import html
import re
import unicodedata

_DROP = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.S | re.I)
_LI = re.compile(r"<li[^>]*>", re.I)
_BLOCK = re.compile(r"<(br|/p|/div|/h[1-6]|/li|/tr)[^>]*>", re.I)
_TAG = re.compile(r"<[^>]+>")
_SPACES = re.compile(r"[ \t\xa0]+")
_BLANKS = re.compile(r"\n\s*\n+")


def strip_html(raw: str | None) -> str:
    """Collapse provider HTML to readable plain text."""
    if not raw:
        return ""
    text = _DROP.sub(" ", raw)
    text = _LI.sub("\n- ", text)
    text = _BLOCK.sub("\n", text)
    text = _TAG.sub(" ", text)
    text = html.unescape(text)
    text = unicodedata.normalize("NFKC", text)
    text = _SPACES.sub(" ", text)
    text = _BLANKS.sub("\n", text)
    return "\n".join(line.strip() for line in text.split("\n")).strip()
