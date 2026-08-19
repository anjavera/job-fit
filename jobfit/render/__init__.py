"""Renderers, and the disclosure logic they share.

The markdown report and the HTML artifact render different markup, but they
must never disclose different facts. Anything that decides *what* is
disclosed lives here; only *how* it looks lives in the two renderers.
"""

__all__ = ["reason_counts", "hidden_note"]


def _backticked(text: str) -> str:
    return f"`{text}`"


def reason_counts(gated: list[dict]) -> list[tuple[str, int]]:
    """Gate reasons with the number of families each removed, biggest first.

    Ties break alphabetically so two renderers of the same data always list
    them in the same order.
    """
    counts: dict[str, int] = {}
    for record in gated:
        for reason in record.get("reasons", ()):
            counts[reason] = counts.get(reason, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))


def hidden_note(shown: int, total: int, min_band: str, flag=_backticked) -> str:
    """One sentence disclosing what --min-band withheld, or "" if nothing was.

    A reader must be able to tell, from the surface in front of them, that
    families were withheld. The artifact is the surface that actually gets
    shared, so it needs this at least as much as the report does.

    `flag` renders the option name in the caller's own markup; the default
    is markdown code ticks.
    """
    hidden = total - shown
    if not hidden:
        return ""
    return (f"Showing {shown} of {total} scored families "
            f"({flag(f'--min-band {min_band}')} hides {hidden}).")
