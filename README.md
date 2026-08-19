# job-fit

Extract every open role from a hosted job board and score how well you match
each one — with a concrete next step for every role you do not yet match.

> **About these scores.** They are one language model's reading of a job
> description against a self-reported profile. They are not a hiring signal,
> they carry the model's biases, and they should not be used to talk you out of
> applying for something you want. Scoring quality is not covered by the test
> suite and cannot be.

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
# supply runs/anthropic/scores.json yourself, then:
python -m jobfit.cli render --scores runs/anthropic/scores.json --out runs/anthropic
```

## Your data stays yours

`profiles/` and `runs/` are gitignored, and `.githooks/pre-commit` refuses to
commit anything under them except `profiles/example.md`. Nothing leaves your
machine except the board requests themselves.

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
