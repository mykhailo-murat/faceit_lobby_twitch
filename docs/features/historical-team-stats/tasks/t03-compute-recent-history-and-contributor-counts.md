---
id: "T3"
title: "Compute recent history and contributor counts"
layer: "domain"
deps: []
blocks: ["T9"]
acs: ["AC-02","AC-07","AC-08"]
files_hint: ["backend/app/statistics/recent.py","backend/tests/test_stats_recent.py"]
owner: "Backend Lead"
estimate: "6h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T3 — Compute recent history and contributor counts

## Place in the sequence

- **Blocked by:** None
- **Blocks:** T9 — Collect player history with bounded retries
- **Wave:** 1 · Independent start.
- **Lane:** Own lane.

## Why (user story)

> **As a** Viewer
> **I want** to see the last 30 completed CS2 matches summarized for each player and keep all five names visible if any history is missing
> **So that** I can compare all five players while watching the stream.
>
> — `spec.md §4, US-01, verbatim` · [Full text](../spec.md)

Deduplicate completed CS2 matches by ID and order by completion time.

## Inlined context

> Authorize reads, resolve the last confirmed snapshot, schedule bounded work and compute summaries.
>
> — `sad.md §5, EBS, abridged` · [Full text](../sad.md)

> Use the latest 30 distinct completed CS2 matches or confirmed shorter history. Give each match equal weight. Show contributing counts.
>
> — `sad.md §8, Aggregation, verbatim` · [Full text](../sad.md)

> V->>V: Show equal-weight metrics and contributing counts
>
> — `sad.md §6, US-01, runtime, abridged` · [Full text](../sad.md)

> Use the verified minimum for complete histories and mark unsupported fields unavailable.
>
> — `adr/0004-require-five-verified-metrics.md §Decision outcome, 0004, verbatim` · [Full text](../adr/0004-require-five-verified-metrics.md)

> Average verified per-match values and report their sample counts.
>
> — `adr/0006-weight-each-match-equally.md §Decision outcome, 0006, verbatim` · [Full text](../adr/0006-weight-each-match-equally.md)

> **Calculation policy.** Wins is the percentage of known outcomes won. Average kills, deaths and assists separately for K/D/A. Average the individual match ratios for K/D and K/R and individual match ADR. Use verified per-match values or compute from kills, deaths, rounds and damage. Exclude undefined ratios with zero denominators. Average available official Rating and Swing values independently. Never infer them from Elo or kills. Keep full precision until presentation. Use the example's decimal comma, integer K/D/A, two decimal places for ratios, Rating and signed Swing, one for ADR and whole percentages for Wins. Use the same Rating rule for each map. Mark empty samples with —.
>
> — `sad.md §8, calculation policy, verbatim` · [Full text](../sad.md)

If a slice conflicts with the implementation, consult its linked source before proceeding.

## Data delta

No DB changes.

## API contract

Internal — no API surface.

## Acceptance criteria

### AC-02 — Historical window invariant

> Given 31 distinct completed CS2 matches, a duplicate record and one ongoing match, the seven recent metrics use only the newest 30 completed matches. The ongoing match and the oldest completed match contribute nothing to those metrics. A duplicated match counts only once. All players share the current match start as the reference time. Reopening the panel, switching teams or a subsequent roster change does not advance the reference time or refresh completed statistics.
>
> — `spec.md §5, AC-02, verbatim` · [Full text](../spec.md)

### AC-07 — Short history

> Given a player with 12 completed matches, the recent summary uses all 12. The recent results show the newest five distinct completed CS2 matches from the same history, or all available results if fewer than five exist. Show these results left to right from oldest to newest. Use W for a win, L for a loss, D for a draw and — for an unknown outcome. Keep unknown outcomes in their original positions. A short history never removes a player from the roster. Use a shorter sample only when the history is confirmed complete. If retrieval stops after 12 of 30 matches, show only independently verified fields and mark unverified aggregates with —.
>
> — `spec.md §5, AC-07, verbatim` · [Full text](../spec.md)

### AC-08 — Missing history error

> When one player has no history or a lookup fails, all five names remain visible. Other players retain their available figures. Keep unavailable fields visible as — and display measured zeros as zero. Missing records never expand the recent summary beyond the latest 30 matches. An unknown map count displays —, while a confirmed absence of matches displays 0. Give every contributing match equal weight. Average per-match K/D, K/R, ADR, K/D/A components, Rating and Swing. Wins is the share of wins among known outcomes. For a verified match window with missing individual values, calculate each aggregate from the matches with the required data and show its contributing match count. If none contribute, show —. For example, 16 matches on Dust II with 14 ratings produce a map count of 16 and an average based on 14 ratings.
>
> — `spec.md §5, AC-08, verbatim` · [Full text](../spec.md)

## Checklist

- [ ] Add a failing regression case in `backend/tests/test_stats_recent.py`.
- [ ] Deduplicate completed CS2 matches by ID and order by completion time. Calculate five outcomes and nine metric components with individual sample sizes. `backend/app/statistics/recent.py`.
- [ ] Run the affected pytest suite and Ruff checks.

## Edge cases

| Case | Behaviour |
|---|---|
| Missing metric inputs | An undefined ratio contributes nothing. Missing values never pull in older matches. |

## Definition of Done

- [ ] Unit tests cover 31 matches, duplicates, an ongoing match, a complete 12-match history, interrupted pagination and unequal durations.
- [ ] Run the affected pytest suite and Ruff checks. Verify the inlined constraints.
