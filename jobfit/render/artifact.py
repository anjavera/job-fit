"""Self-contained HTML report. No external resources — a strict CSP blocks them."""
import html

from ..scoring import band, validate, weighted
from . import hidden_note, reason_counts
from .report import BAND_FLOORS, DISCLAIMER, MIN_BAND_CHOICES

_KEY = {"Worth applying now": "now", "Reach": "reach",
        "Long shot": "long", "Not viable now": "no"}

_TOKENS = """
  --bg:#eef1f4; --surface:#ffffff; --sunk:#e4e9ed; --ink:#16202b; --body:#2b3742;
  --muted:#62717f; --line:#d3dae0; --accent:#1d4e6b; --track:#dde3e8;
  --now:#2f7d55; --reach:#9a6a15; --long:#5f7080; --no:#8c3f3f;
"""
_DARK = """
  --bg:#10161c; --surface:#182029; --sunk:#131a21; --ink:#e8eef3; --body:#c5d0d9;
  --muted:#8697a4; --line:#2a3641; --accent:#6ea8c9; --track:#232e38;
  --now:#63b98a; --reach:#d5a548; --long:#8fa3b3; --no:#d17f7f;
"""


def _screened_html(gated: list[dict] | None, e) -> str:
    """The disclosure footer, mirroring report.py's `_screened_out`.

    The artifact is the surface that actually gets shared, so omitting the
    footer here would drop the disclosure exactly where it matters most.
    `None` means no gate data; `[]` means gate data showing nothing was cut.
    """
    if gated is None:
        return ""
    counts = reason_counts(gated)
    table = ""
    if counts:
        body = "".join(
            f"<tr><td><code>{e(reason)}</code></td><td>{n}</td></tr>"
            for reason, n in counts)
        table = ("<table><thead><tr><th>Reason</th><th>Families</th></tr></thead>"
                 f"<tbody>{body}</tbody></table>")
    return (
        '<section class="screened"><h2>What was screened out</h2>'
        f"<p>{len(gated)} role families were removed by the mechanical gate "
        "before scoring. They are listed with their reasons in "
        f"<code>gated.json</code>.</p>{table}"
        "<p>The gate is blunt on purpose. <code>seniority-in-title</code> matches "
        "<code>lead</code> and <code>partner</code>, which read as junior in a few "
        "titles. If a role you want is in that list, it is yours to pull back.</p>"
        "</section>")


def render_artifact(doc: dict, min_band: str = "none",
                    gated: list[dict] | None = None) -> str:
    if min_band not in MIN_BAND_CHOICES:
        raise ValueError(f"unknown --min-band '{min_band}'")
    validate(doc)
    floor = BAND_FLOORS[min_band]
    e = html.escape

    rows = sorted(({**s, "score": weighted(s["dimensions"])} for s in doc["scores"]),
                  key=lambda r: -r["score"])
    shown = [r for r in rows if r["score"] >= floor]

    # The artifact is the surface that gets shared, so it has to disclose
    # everything the report does: that --min-band withheld families, and
    # why a family the model rejected was rejected.
    note = hidden_note(len(shown), len(rows), min_band, flag=str)
    withheld = f'<p class="withheld">{e(note)}</p>' if note else ""

    cards = []
    for r in shown:
        k = _KEY[band(r["score"])]
        regate = ""
        if (r.get("regate") or "").strip():
            regate = (f'<div class="regate"><span class="lbl">Re-gated</span>'
                      f'<p>{e(r["regate"])}</p></div>')
        path = ""
        if (r.get("path") or "").strip():
            path = (f'<div class="path"><span class="lbl">Path</span>'
                    f'<p>{e(r["path"])}</p></div>')
        cards.append(
            f'<article class="role">'
            f'<h3>{e(r["family"])}</h3>'
            f'<div class="gauge"><span class="num">{r["score"]}</span>'
            f'<span class="track"><span class="fill f-{k}" style="width:{r["score"]}%"></span>'
            f'<span class="tick"></span></span>'
            f'<span class="bandname b-{k}">{band(r["score"])}</span></div>'
            f'<p class="why">{e(r["why"])}</p>{regate}{path}</article>')

    return f"""<title>{e(doc['board'])} board fit</title>
<style>
:root {{{_TOKENS}}}
@media (prefers-color-scheme:dark) {{ :root:not([data-theme="light"]) {{{_DARK}}} }}
:root[data-theme="dark"] {{{_DARK}}}
*{{box-sizing:border-box}}
body {{margin:0;background:var(--bg);color:var(--body);
 font:16px/1.65 ui-serif,Charter,Georgia,serif}}
.wrap{{max-width:56rem;margin:0 auto;padding:3rem 1.25rem 5rem}}
h1{{font-family:ui-sans-serif,system-ui,sans-serif;font-weight:680;
 letter-spacing:-.025em;color:var(--ink);margin:0 0 .5rem;text-wrap:balance}}
.sub{{color:var(--muted);margin:0 0 2rem}}
.disclaimer{{background:var(--surface);border:1px solid var(--line);
 border-left:3px solid var(--accent);padding:1.1rem 1.3rem;margin:0 0 2.5rem}}
.role{{background:var(--surface);border:1px solid var(--line);
 padding:1.5rem 1.6rem;margin:0 0 .9rem}}
.role h3{{font-family:ui-sans-serif,system-ui,sans-serif;font-weight:620;
 font-size:1.1rem;color:var(--ink);margin:0 0 .9rem;text-wrap:balance}}
.gauge{{display:grid;grid-template-columns:2.9rem 1fr auto;align-items:center;
 gap:.9rem;margin:0 0 .9rem}}
.num{{font:600 1.5rem/1 ui-monospace,Consolas,monospace;color:var(--ink);
 text-align:right;font-variant-numeric:tabular-nums}}
.track{{position:relative;display:block;height:.5rem;background:var(--track)}}
.fill{{position:absolute;inset:0 auto 0 0}}
.f-now{{background:var(--now)}} .f-reach{{background:var(--reach)}}
.f-long{{background:var(--long)}} .f-no{{background:var(--no)}}
.tick{{position:absolute;left:60%;top:-.3rem;bottom:-.3rem;width:2px;
 background:var(--ink);opacity:.55}}
.bandname{{font:500 .72rem/1 ui-monospace,Consolas,monospace;letter-spacing:.07em;
 text-transform:uppercase;white-space:nowrap}}
.b-now{{color:var(--now)}} .b-reach{{color:var(--reach)}}
.b-long{{color:var(--long)}} .b-no{{color:var(--no)}}
.why{{margin:0 0 .9rem}}
.withheld{{color:var(--muted);font-size:.92rem;margin:0 0 1.5rem}}
.path,.regate{{background:var(--sunk);border-left:2px solid var(--accent);
 padding:.85rem 1rem}}
.regate{{border-left-color:var(--no);margin:0 0 .9rem}}
.path .lbl,.regate .lbl{{display:block;font:500 .68rem/1 ui-monospace,Consolas,monospace;
 letter-spacing:.13em;text-transform:uppercase;color:var(--muted);margin:0 0 .35rem}}
.path p,.regate p{{margin:0;font-size:.96rem}}
.screened{{margin:2.5rem 0 0;padding:1.5rem 1.6rem;background:var(--sunk);
 border:1px solid var(--line)}}
.screened h2{{font-family:ui-sans-serif,system-ui,sans-serif;font-weight:620;
 font-size:1rem;color:var(--ink);margin:0 0 .8rem}}
.screened p{{font-size:.92rem;color:var(--muted);margin:0 0 .9rem}}
.screened p:last-child{{margin:0}}
.screened table{{border-collapse:collapse;font-size:.88rem;margin:0 0 1rem}}
.screened th,.screened td{{text-align:left;padding:.3rem 1.6rem .3rem 0;
 border-bottom:1px solid var(--line);color:var(--body)}}
.screened th{{font:500 .68rem/1 ui-monospace,Consolas,monospace;letter-spacing:.1em;
 text-transform:uppercase;color:var(--muted)}}
.screened td:last-child{{font-family:ui-monospace,Consolas,monospace;text-align:right;
 font-variant-numeric:tabular-nums}}
.screened code{{font-family:ui-monospace,Consolas,monospace;font-size:.9em}}
</style>
<div class="wrap">
<h1>{e(doc['board'])} board, honestly rated</h1>
<p class="sub">Scored against {e(doc['profile'])} &middot; fetched {e(doc['fetched'])}</p>
<div class="disclaimer">{e(DISCLAIMER)}</div>
{withheld}
{''.join(cards)}
{_screened_html(gated, e)}
</div>
"""
