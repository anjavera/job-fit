---
name: job-fit
description: Extract every open role from a hosted job board and score how likely the user is to land each one, with a concrete path for every near miss. Use when the user asks to analyze a company's job board, rate their fit for roles, or find realistic openings.
---

# job-fit

Runs the pipeline in `jobfit/`. You do the judgment; the CLI does everything else.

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

## 4. Score

For each survivor that is not re-gated, score four dimensions 0–100:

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

Write `runs/<slug>/scores.json` per the schema in the spec, with
`rubric_version: 1`.

## 5. Render

```bash
python -m jobfit.cli render --scores runs/acme/scores.json --out runs/acme
```

Add `--min-band reach` only if the user asks to hide long shots. Default shows
everything: bands inform, they do not filter.
