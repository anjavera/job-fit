---
name: job-fit
description: Extract every open role from a hosted job board and score how likely the user is to land each one, with a concrete path for every near miss. Use when the user asks to analyze a company's job board, rate their fit for roles, or find realistic openings.
---

# job-fit

Runs the pipeline in `jobfit/`. You do the judgment; the CLI does everything else.

## Arguments

Invoked as `/job-fit <provider> <slug>`, e.g. `/job-fit greenhouse anthropic`.

- **provider** — one of `greenhouse`, `lever`, `ashby`. See `docs/boards.md`.
- **slug** — the company's path segment on that board.

Both are optional. Ask for whichever is missing rather than guessing; a
wrong slug fetches a real board belonging to someone else. `<slug>` is also
the run directory: everything is written to `runs/<slug>/`.

## Never drop a family

The one outcome this tool must never produce is a role quietly disappearing
from someone's job search. Every family in `survivors.json` ends up in
`scores.json` — every single one, including the ones you reject. Omitting a
family from `scores.json` is never correct, whatever the reason for
rejecting it. Rejection is recorded in the entry, never by leaving the entry
out.

## 1. Assemble the profile

If `profiles/<name>.md` does not exist, build it. Ask the user to name their
sources — never go looking. Sources may include a resume (use `pypdf` for PDFs),
a GitHub account, project directories, and any files they point you at,
including their own memory files or skills.

Rules, non-negotiable:
- Every claimed skill names its evidence — a repo, a running system, a stated fact
- Nothing is inferred from adjacency
- Gaps are recorded as plainly as strengths; the gaps are what the paths address
- Never read a path the user did not name

## 2. Fetch and gate

```bash
python -m jobfit.cli fetch --provider greenhouse --slug acme --regions US --out runs/acme
python -m jobfit.cli gate --csv runs/acme/jobs.csv --out runs/acme
```

`survivors.json` means "not obviously closed", not "a fit".

## 3. Re-gate by judgment

Read `survivors.json`. Mechanical rules miss two things by design:

- Roles stating no year count that still need deep expertise (frontier research,
  kernel engineering, silicon). Re-gate as `frontier-depth`.
- Roles where the smallest quoted year figure masked a senior requirement.
  Re-gate as `misparsed-years`.

Also catch hard blockers no regex covers — a required language, a licence, a
certification. Record these in the entry's `regate` field with the reason.

Re-gating is the only backstop for the documented `min_years` limitation, so
it has to be visible. **A re-gated family is still scored and still written
to `scores.json`,** exactly like every other family — all four dimensions,
a `why`, and a `path` if it scores under 60 — with its `regate` field
carrying the reason instead of `null`. `report.py` and the artifact both
have a branch that renders that reason.

Dropping a re-gated family from `scores.json` would make it vanish from
every output the user sees: `gated.json` holds only mechanical-gate output,
and `validate()` rejects an entry missing any dimension, so an unscored
family cannot legally appear in `scores.json` either. The role would be
gone with no reason given anywhere. Never do this.

## 4. Score

Score **every** survivor across four dimensions 0–100 — the re-gated ones
included:

| Dimension | Weight | Measures |
|---|---|---|
| `hard_requirements` | 40% | Stated must-haves vs. documented evidence |
| `skill_overlap` | 30% | Specific evidence mapped to specific responsibilities |
| `credential_gap` | 20% | Distance from the typical hire's background |
| `logistics` | 10% | Location, work setup, comp realism |

Write `why` and, for anything scoring under 60, `path`.

**`path` must name a specific thing** — a credential, a portfolio piece, a bridge
job title. "Gain more experience" is a defect, and the renderer will reject it.

**Refuse to flatter.** Overstating someone's odds wastes their time on
applications that will not land. Say plainly when the honest answer is that
nothing on a board is currently within reach — then make the paths the substance
of the report.

Write `runs/<slug>/scores.json` with `rubric_version: 1`, per the schema in
the README ("The `scores.json` schema"). Before writing it, check that it
holds one entry for every family in `survivors.json`. If the counts differ,
you have dropped someone's role — fix it rather than rendering.

## 5. Render

```bash
python -m jobfit.cli render --scores runs/acme/scores.json --out runs/acme
```

Add `--min-band reach` only if the user asks to hide long shots. Default shows
everything: bands inform, they do not filter.
