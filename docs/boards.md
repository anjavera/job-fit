# Board compatibility

A board is supported when it publishes a public JSON endpoint. Boards that do
not are marked unsupported rather than served by a scraper that breaks quietly
and hands you a half-empty report you trust.

| Provider | Status | Endpoint | Notes |
|---|---|---|---|
| Greenhouse | supported | `boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true` | Full descriptions in one call. Slug is the path in `job-boards.greenhouse.io/<slug>`. |
| Lever | supported | `api.lever.co/v0/postings/{slug}?mode=json` | Returns a bare array. Uses `categories.allLocations` when a posting lists more than one location, falling back to the single `categories.location`. |
| Ashby | supported | `api.ashbyhq.com/posting-api/job-board/{slug}` | Slug is the path in `jobs.ashbyhq.com/<slug>`. `location` plus each `secondaryLocations[i].location` become separate entries. |
| LinkedIn | unsupported | — | No public postings API. Scraping is against terms of service. |
| Indeed | unsupported directly | — | Use the Indeed MCP server if you have it available. |
| Custom career pages | unsupported | — | Export the listings yourself and supply a CSV matching `jobfit/normalize.py:CSV_FIELDS`. |

## Gate limitations that vary by board

The mechanical gate is deliberately blunt, and two of its rules land differently
depending on how a board names its roles. Neither is a bug to fix in an adapter;
both are disclosed in every report's *What was screened out* footer.

**Ambiguous seniority tokens.** `seniority-in-title` matches `lead` and
`partner`, which are seniority markers in most titles and ordinary domain
vocabulary in a few. On a board with a demand-generation function, "Lead
Generation Specialist" is a junior role that the gate will close. Measured
against Anthropic's 439-title board, 41 titles matched only on those two tokens
and all 41 were genuinely senior, so the tokens stay. If your board is different,
read `gated.json` — every entry carries the rule that fired.

**Smallest stated year wins.** `min_years` reads the lowest number in the
description, so a listing wanting "5-8 years" that also mentions "1-2 years" of
something else passes the gate. Roles stating no year count pass regardless of
true seniority. Both are caught by the model's re-gate step, never by the gate.

## Adding a provider

Write one adapter in `jobfit/boards/` exposing `name`, `slug_help`, and
`fetch(slug, *, opener=None) -> list[Job]`, add one fixture under
`tests/fixtures/`, and register it in `ADAPTERS` in `jobfit/cli.py`. No other
module changes.

Two things every adapter owes its caller, because the CLI does not check them
for you: raise `BoardError` when the board returns an unexpected shape, naming
the provider and pointing here, and raise `BoardError` when the board lists no
open roles. The second one matters — without it an empty board renders an empty
report that reads like a real answer.

## Reporting a broken board

If a supported provider starts returning an unexpected shape, the error names
the provider and points here. Add a row describing what changed.
