# job-fit — Design

**Date:** 2026-08-18
**Status:** Approved for planning

## Context

This began as a one-off: extract every open Anthropic requisition and rate how
likely a specific candidate is to land each one. That run worked — 461 reqs pulled
from Greenhouse, collapsed to 429 title families, 351 gated mechanically, 14 scored
by judgment, rendered to a markdown report and a published artifact.

The pipeline generalizes to any company on a hosted board, and the scoring method
proved useful precisely because it refused to flatter. Both are worth keeping.

**Two audiences, one repo.** The tool is public. The data is private.

## Principles

These bind the implementation. They are not background.

1. **Refuse to flatter.** The tool's value is an honest read, not an encouraging
   one. A score that overstates someone's odds wastes their time on applications
   that will not land, which is a worse outcome than a discouraging number.
2. **Never talk anyone out of applying.** Bands inform; they do not filter. The
   tool never silently drops a role — only the applicant chooses to hide one.
3. **A score without a path is a defect.** Any role below the applying threshold
   must carry a specific, concrete next step. "Gain more experience" is not one.
4. **Say what is not covered.** Unsupported boards, unverifiable scoring quality,
   and known gate limitations are documented, not implied away.

## Goals

- Extract all open roles from any Greenhouse, Lever, or Ashby board
- Screen mechanically, score by judgment, render a report and a shareable artifact
- Be safe to make public by construction, never by remembering to scrub
- Be usable by a stranger with Claude Code and no context on this project

## Non-goals

- Resume rewriting, cover letters, or submitting applications
- A hosted service, a web UI, or a database
- Configurable rubric weights
- Scraping boards that do not publish a public API

## Architecture

The system has a hard seam between deterministic work and judgment work. Code
cannot read a job description and tell you a self-taught candidate's odds against
it. A model cannot be trusted to produce byte-identical CSV parsing on every run.
So the two halves are separated and joined by a file.

```
board API → raw.json → jobs.csv + families.json → gates → survivors.json
                                                              ↓
                                                      [ MODEL SCORES ]
                                                              ↓
                                          scores.json → report.md + artifact.html
```

`scores.json` is the contract. Everything upstream and downstream of the model is
plain Python with no LLM dependency. This buys three things: reports re-render for
free, gates and families are unit-testable offline, and the scoring engine can be
swapped later without touching anything else.

### Modules

| Module | Responsibility | Depends on |
|---|---|---|
| `jobfit/boards/greenhouse.py`, `lever.py`, `ashby.py` | Fetch a board, emit normalized `Job` records | network |
| `jobfit/boards/base.py` | The `Job` dataclass and the adapter protocol | nothing |
| `jobfit/normalize.py` | HTML→text, `Job` records → CSV rows | nothing |
| `jobfit/families.py` | Collapse requisitions into title families | nothing |
| `jobfit/gates.py` | Mechanical screening rules → `GateResult(passed, reasons)` | nothing |
| `jobfit/cache.py` | Content-hash score cache | nothing |
| `jobfit/render/report.py` | scores + families → markdown | nothing |
| `jobfit/render/artifact.py` | scores + families → self-contained HTML | nothing |
| `jobfit/cli.py` | `jobfit fetch \| gate \| render` | all of the above |
| `skill/SKILL.md` | Orchestration, the scoring prompt, the rubric | the CLI |

Each module answers the three questions cleanly: what it does, how you call it,
what it depends on. Nothing below `cli.py` imports anything above it.

### Board adapters

Each adapter maps one provider's API onto the shared `Job` record:

```
Job: id, title, department, locations[], url, posted, updated, description_text
```

Known endpoints:
- Greenhouse — `boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true`
  (verified working; returns full descriptions in one call)
- Lever — `api.lever.co/v0/postings/{slug}?mode=json`
- Ashby — `api.ashbyhq.com/posting-api/job-board/{slug}`

Descriptions arrive as HTML and are stripped to text by a shared helper, reusing
the `strip_html` logic already proven in the Anthropic run (list items become
`- ` lines, block tags become newlines, entities unescaped, NFKC normalized).

Adding a provider means writing one adapter and one fixture. No other module
changes.

**Coverage ceiling, stated up front.** The adapter pattern expands coverage
cheaply, but only across ATS-hosted boards that publish JSON. Aggregators
(LinkedIn, Indeed) and bespoke career pages do not, and covering them would mean
scraping — fragile, frequently against terms of service, and prone to handing
someone a half-empty report they trust. `docs/boards.md` carries the compatibility
table: provider, status, endpoint, known issues. A board that cannot be supported
is marked **unsupported** rather than served by a scraper that breaks quietly.

Two legitimate fallbacks are documented there: the Indeed MCP server, where a user
has it available, and a user-supplied export. Nothing beyond those is guessed at.

### Profile sources

A resume alone is a poor input for exactly the candidates this tool is most useful
to. The Anthropic run only produced anything worth reading because the profile was
assembled from evidence the resume did not contain — a GitHub account, project
directories, and running systems. A self-taught applicant handing over only a
resume gets a profile that understates them, and then scores computed against it.

So a profile is assembled from **explicitly listed sources**:

- the resume (PDF or DOCX; PDF text extraction via `pypdf`)
- a GitHub account — repo names, languages, descriptions, dates
- local project directories
- any files the user names, including their own Claude memory files or skills

`SKILL.md` guides the assembly the way the Anthropic run did: each claimed skill
names its evidence, nothing is inferred from adjacency, and gaps are recorded as
plainly as strengths, because the gaps are what the paths address.

**Every source is listed explicitly by the user. Nothing is auto-scanned.**
Discovering and reading someone's memory directory without being pointed at it is
a privacy violation even when the output never leaves their machine.

### Gates

Mechanical, judgment-free, each recording *which* rule fired — the reason is the
actionable part, not the exclusion:

- seniority token in title (senior, staff, principal, lead, manager, director,
  head of, VP, chief, architect, roman numerals)
- minimum stated years ≥ threshold (default 3)
- security clearance mentioned
- doctorate mentioned
- no location in the user's eligible regions (from `--regions`, default `US`;
  matched against the normalized location string, not a geocoder)

Gate rules live in `gates.py` as data, not scattered regex. They are the one thing
users will legitimately want to adjust — a senior candidate wants the seniority
gate inverted — so the constants are exported and documented even though there is
no config file.

**Known limitation, carried forward from the Anthropic run:** the year regex reads
the *smallest* number it finds, so "1-2 years of private sector experience" inside
a listing wanting "5-8 years in insider risk" passes the gate. Roles that state no
year count at all also pass regardless of true seniority — 35 research roles did
exactly that. Both are caught by the model in the re-gate step, which is why that
step is mandatory rather than optional, and why gate output is named
`survivors.json` rather than `matches.json`.

**Second known limitation: ambiguous seniority tokens.** `lead` and `partner`
are seniority markers in most titles and ordinary domain vocabulary in a few —
"Lead Generation Specialist" and "Partner Enablement Associate" are junior roles
that the title gate would close. Measured against the 439-title Anthropic board,
41 titles matched only on those two tokens and *all 41 were genuinely senior*, so
the tokens stay: loosening them would send 41 extra families to be scored and
re-gated for no gain. The exposure is to other boards, particularly ones with a
demand-generation function, and it is handled by disclosure rather than by
loosening the gate — see *What was screened out* below. Positional heuristics
were tested and rejected: gating `lead` only when trailing or before a comma
correctly keeps "Lead, Frontier Red Team" but wrongly frees "Lead Data Scientist,
Platform Product" and "Partnerships Lead Southern Europe".

### What was screened out

The gated set never reaches the model, so without disclosure a reader of the
report alone cannot tell that most of the board was removed, let alone why. The
report therefore ends with a short **What was screened out** footer: the total
gated count, a count per firing reason, and a pointer to `gated.json` for the
list. A footer, not a section — a handful of lines carrying reason counts, not a
second copy of the board.

This is what makes the two limitations above survivable rather than silent. An
applicant whose board yields a "Lead Generation Specialist" sees
`seniority-in-title` in the counts, opens `gated.json`, and pulls it back. The
tool still never decides for them; it only has to admit what it did.

A "miscellaneous" bucket for roles the gate is unsure about is deliberately not
built. Every excluded role already carries the specific rule that fired, and a
named reason is strictly more actionable than an unsure pile. Roles the mechanical
pass lets through but the model rejects are likewise not miscellaneous: they carry
a `regate` reason (`frontier-ML-depth`, `senior-IC-bar`, `language-requirement`)
and render with it.

### The scoring contract

`scores.json`:

```json
{
  "profile": "profiles/example.md",
  "board": "anthropic",
  "fetched": "2026-08-18",
  "rubric_version": 1,
  "scores": [
    {
      "family": "Technical Specialist, Claude Code",
      "regate": null,
      "dimensions": {"hard_requirements": 30, "skill_overlap": 55,
                     "credential_gap": 25, "logistics": 85},
      "why": "…",
      "path": "…"
    }
  ]
}
```

Weights are fixed at hard requirements 40%, skill overlap 30%, credential gap 20%,
logistics 10%. Bands: Worth applying now 60+, Reach 35–59, Long shot 15–34, Not
viable now below 15 or gated. `regate` is non-null when the model rejects a family
the mechanical pass let through, and carries the reason.

Two invariants the renderer enforces, failing loudly rather than rendering a
degraded report:

1. Every family scoring under 60 has a non-empty `path`.
2. Every `why` is non-empty.

The first exists because a score without a path is the failure mode this whole
tool was built to avoid.

### Band filtering — the applicant's choice

`scores.json` always contains every scored family. `--min-band` controls only what
gets rendered:

```
jobfit render --min-band reach      # hide Long shot and below
jobfit render --min-band none       # everything (default)
```

The default shows everything. An applicant who only wants to look at Reach and
above can say so; the tool never makes that call for them. Because filtering is a
render-time concern, changing your mind is a re-render, not a re-score — it costs
nothing and touches no model.

### Repository layout

```
job-fit/
  jobfit/                  package (above)
  skill/SKILL.md           the Claude Code skill
  profiles/
    example.md             tracked — a fictional profile
    .gitignore             ignores everything except example.md
  runs/                    gitignored entirely
    .cache/                content-hash score cache
  docs/boards.md           board compatibility table
  tests/
    fixtures/              recorded board responses
  .githooks/pre-commit     blocks profile/run data
  README.md
```

### Privacy, by construction

The repo is public; a real profile contains a home address, phone number, and
email addresses. Three layers, because remembering to scrub is not a layer:

1. `profiles/.gitignore` — ignore-by-default, `!example.md` the sole exception
2. `runs/` gitignored entirely
3. `.githooks/pre-commit` rejects any staged path under `profiles/` or `runs/`
   that is not `profiles/example.md`, with a message explaining why

The hook ships in-repo and is enabled by `git config core.hooksPath .githooks`.
It is short and readable on purpose — it must be reviewable before it is trusted.

The repo starts **private**. Publishing is a separate, deliberate step taken only
after a full `git log -p` review confirms no personal data ever landed in history.

### Honesty about what this is

The README opens with a boxed callout, and the CLI prints on first run: these
scores are one language model's reading of a job description against a
self-reported profile. They are not a hiring signal, they carry the model's
biases, and they should not be used to talk anyone out of applying for something
they want.

Prominence comes from placement and formatting — a callout at the top of the
README, distinct styling in the artifact — in ordinary sentence case. Not
all-caps: capitalized blocks read more slowly and pattern-match to legal
boilerplate readers have trained themselves to skip, which costs the disclaimer
the attention it exists to get.

## Error handling

- Unknown board slug → 404 caught, message naming where the slug appears in a
  careers URL for that provider
- Empty `jobs` array → warn and exit non-zero rather than render an empty report
- Network timeout → three retries with backoff, then a clear failure
- Malformed `scores.json` → validate against the schema and report the offending
  family by name, never a raw traceback
- Fetched req count not matching written CSV row count → hard failure; silent
  truncation is the easiest error to miss and the costliest to trust
- Board returns an unexpected shape → fail with the provider name and a pointer to
  `docs/boards.md`, and record it there as a known issue

## Testing

- `families.py`, `gates.py` — pure functions, unit tests over a checked-in fixture
  board covering the known-limitation cases above by name
- Board adapters — recorded fixtures, no live network in the suite
- Renderers — snapshot tests against a fixture `scores.json`
- Invariant tests — a sub-60 family with an empty `path` must fail the build
- CSV row-count assertion — tested against a deliberately truncated fixture
- Cache — same description plus same `rubric_version` hits; either one changing misses

Scoring *quality* is not unit-testable. The README says so rather than implying
coverage that does not exist.

## Caching

Two caches, both local to the user, both in gitignored `runs/`:

**Raw board JSON**, keyed `{slug}-{date}.json`, so re-runs and re-renders skip the
fetch.

**Scores**, keyed by a content hash of the job description text plus
`rubric_version`. On an exact hash match the prior score is reused; any change to
the description or a rubric bump misses and re-scores. This is exact-match reuse,
not a heuristic about whether a requisition "meaningfully changed" — there is no
staleness window and nothing plausible-but-wrong can survive a description edit.
Re-running the same board a week later costs model time only for reqs that
actually changed.

## Migration from the existing run

The Anthropic run's working scripts (`to_csv.py`, `gate.py`, `build_report.py`,
`build_artifact.py`) become the seed for `normalize`, `gates`, and `render`. They
are proven against a real 461-req board; the port is mostly extracting hardcoded
Greenhouse assumptions into the adapter and lifting the artifact's design tokens
into a template. `C:\dev\anthropic-job-fit` stays as-is — a completed run, not a
thing to migrate.

## Roadmap

A standalone CLI that scores via an Anthropic API key, for users without Claude
Code, is **not currently supported**. The `scores.json` seam means it can be added
without touching extraction or rendering. It is not being built now because it
would mean key handling, cost estimation, rate limits and prompt versioning before
the tool has a single user. Stated as a fact about the architecture, not a
commitment to a date.
