# Job Fit

Extract ***every*** open role from a hosted job board and score how well you match
each one — with a concrete next step for every role you do not yet match. 

> **About these scores.** They are one language model's reading of a job so take these scores with a grain of salt. If the job you want isn't listed ask your LLM for their reasoning, if you're lacking in certain areas it's also good to ask for a path towards qualifying for the job not listed. Remember every LLM's disclaimer : double check their responses! Especially when you feel that it is inaccurate.      

## What this repo installs on your machine

Cloning this repo puts two things in place that act on your machine, neither
enabled or run without you noticing them:

- `.githooks/pre-commit` — you enable it yourself with
  `git config core.hooksPath .githooks`. Until you run that command it does
  nothing. Once enabled, it blocks commits of anything under `profiles/` or
  `runs/` except `profiles/example.md`.
- `.claude/skills/job-fit/SKILL.md` — a Claude Code skill that becomes
  visible to your agent as soon as you open the repo in Claude Code, no
  extra step required.

Both files are deliberately short and readable. Read them before running
either.

## Requirements

Python 3.11+. The core package uses the standard library only. `pypdf` is an
optional extra, used only to read a resume when building a profile.

## Quickstart

```bash
git clone <this repo> && cd job-fit
git config core.hooksPath .githooks     # enables the privacy guard
pip install -e ".[dev,profile]"
```

Then, in Claude Code:

```
/job-fit greenhouse anthropic
```

The skill builds your profile from sources you name, fetches the board, screens
it, scores what survives, and writes a report plus a shareable HTML page to
`runs/<slug>/`.

## Without Claude Code

Extraction and rendering work standalone; scoring does not. A CLI that scores
via an API key is **not currently supported** — the `scores.json` seam makes it
straightforward to add.

```bash
python -m jobfit.cli fetch --provider greenhouse --slug anthropic --out runs/anthropic
python -m jobfit.cli gate --csv runs/anthropic/jobs.csv --out runs/anthropic
# write runs/anthropic/scores.json yourself, to the schema below, then:
python -m jobfit.cli render --scores runs/anthropic/scores.json --out runs/anthropic
```

### The `scores.json` schema

`gate` writes `survivors.json`. Score each family in it and write the result
as `scores.json`:

```json
{
  "profile": "profiles/example.md",
  "board": "anthropic",
  "fetched": "2026-08-18",
  "rubric_version": 1,
  "scores": [
    {
      "family": "Technical Specialist",
      "regate": null,
      "dimensions": {"hard_requirements": 30, "skill_overlap": 55,
                     "credential_gap": 25, "logistics": 85},
      "why": "what the evidence does and does not cover",
      "path": "one specific credential, portfolio piece, or bridge role"
    }
  ]
}
```

| Field | Meaning |
|---|---|
| `profile`, `board`, `fetched` | Free text, shown in the report header. |
| `rubric_version` | Must be `1`. Rendering refuses a mismatch rather than mixing rubrics. |
| `family` | The family name from `survivors.json`. |
| `dimensions` | All four required, each a number 0–100: `hard_requirements` (40%), `skill_overlap` (30%), `credential_gap` (20%), `logistics` (10%). |
| `why` | Required, non-empty. |
| `path` | **Required and non-empty for any family whose weighted score is under 60.** A score without a next step is the failure this tool exists to avoid, and rendering will refuse it by name. |
| `regate` | `null` normally. When you reject a family on judgment the mechanical gate could not apply, set it to the reason — the role is still scored and still listed, carrying that reason. |

Every family in `survivors.json` belongs in `scores.json`, including the
ones you reject. `gated.json` holds mechanical-gate output only, so a family
left out of `scores.json` appears in no output at all.

`render` validates all of this before writing anything, and names the
offending family when it refuses.

## Your data stays yours

Nothing leaves your machine except the board requests themselves. Your
profile and your generated reports are held back by three layers, and the
first two are on from the moment you clone:

1. The root `.gitignore` ignores `runs/` and everything in `profiles/`
   except `profiles/example.md` and `profiles/.gitignore`.
2. `profiles/.gitignore` ignores the same set again, from inside the
   directory it protects, so the rule survives moving the directory.
3. `.githooks/pre-commit` refuses to *commit* anything under `profiles/` or
   `runs/` except those two files. This layer is opt-in: it does nothing
   until you run `git config core.hooksPath .githooks`.

Layers 1 and 2 are ignore rules, not a lock — `git add -f` overrides them,
which is what layer 3 is for. Enable the hook.

## How scoring works

Two passes. Mechanical gates remove obviously-closed roles — seniority in the
title, stated year counts, clearance, doctorate, ineligible region — each
recording *which* rule fired. Then judgment scores what survives across four
weighted dimensions: hard requirements 40%, skill overlap 30%, credential gap
20%, logistics 10%.

Bands: Worth applying now 60+, Reach 35–59, Long shot 15–34, Not viable now
below 15. Use `--min-band reach` to hide long shots; the default shows
everything.

Known gate limitations are documented and under test in `tests/test_gates.py`.

## Supported boards

Greenhouse, Lever, Ashby. See [docs/boards.md](docs/boards.md) for the full
table and how to add a provider.
