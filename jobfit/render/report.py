"""Markdown report.

Filtering is a render concern only: scores.json always holds every family,
so changing --min-band is a re-render, never a re-score.
"""
from ..scoring import band, validate, weighted

MIN_BAND_CHOICES = ("none", "long-shot", "reach", "worth-applying")
BAND_FLOORS = {"none": 0, "long-shot": 15, "reach": 35, "worth-applying": 60}

DISCLAIMER = (
    "These scores are one language model's reading of a job description "
    "against a self-reported profile. They are not a hiring signal, they "
    "carry the model's biases, and they should not be used to talk anyone "
    "out of applying for something they want."
)


def render_report(doc: dict, min_band: str = "none",
                  gated: list[dict] | None = None) -> str:
    if min_band not in MIN_BAND_CHOICES:
        raise ValueError(
            f"unknown --min-band '{min_band}'; choose one of {', '.join(MIN_BAND_CHOICES)}"
        )
    validate(doc)
    floor = BAND_FLOORS[min_band]

    rows = sorted(
        ({**e, "score": weighted(e["dimensions"])} for e in doc["scores"]),
        key=lambda e: -e["score"],
    )
    shown = [r for r in rows if r["score"] >= floor]
    hidden = len(rows) - len(shown)

    out = [f"# {doc['board']} — Fit Report", ""]
    out += [f"Board `{doc['board']}` fetched {doc['fetched']}, scored against "
            f"`{doc['profile']}`.", "", f"> {DISCLAIMER}", ""]

    if hidden:
        out += [f"Showing {len(shown)} of {len(rows)} scored families "
                f"(`--min-band {min_band}` hides {hidden}).", ""]

    out += ["| Score | Band | Role |", "|---:|---|---|"]
    out += [f"| {r['score']} | {band(r['score'])} | {r['family']} |" for r in shown]
    out.append("")

    for r in shown:
        out += [f"### {r['score']} · {r['family']}", "", f"*{band(r['score'])}*", "",
                r["why"], ""]
        if r.get("regate"):
            out += [f"**Re-gated:** {r['regate']}", ""]
        if (r.get("path") or "").strip():
            out += [f"**Path:** {r['path']}", ""]

    out += _screened_out(gated)
    return "\n".join(out)



def _screened_out(gated: list[dict] | None) -> list[str]:
    """The disclosure footer.

    Gated roles never reach the model, so the report has to say so. Each one
    carries the rule that fired; the counts point at `gated.json` for the list.
    `None` means the caller had no gate data. An empty list means it had gate
    data and nothing was screened out, which is worth saying out loud.
    """
    if gated is None:
        return []
    counts: dict[str, int] = {}
    for record in gated:
        for reason in record.get("reasons", ()):
            counts[reason] = counts.get(reason, 0) + 1
    out = ["## What was screened out", "",
           f"{len(gated)} role families were removed by the mechanical gate "
           "before scoring. They are listed with their reasons in "
           "`gated.json`.", ""]
    if counts:
        out += ["| Reason | Families |", "|---|---:|"]
        out += [f"| `{reason}` | {n} |" for reason, n in
                sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]
        out.append("")
    out += ["The gate is blunt on purpose. `seniority-in-title` matches `lead` "
            "and `partner`, which read as junior in a few titles. If a role you "
            "want is in that list, it is yours to pull back.", ""]
    return out
