---
id: "T6"
title: "Normalize bounded FACEIT history pages"
layer: "infra"
deps: ["T1"]
blocks: ["T9"]
acs: ["AC-02","AC-07","AC-08","AC-11"]
files_hint: ["backend/app/statistics/history.py","backend/app/integrations/faceit/history.py","backend/tests/test_stats_history.py"]
owner: "Backend Lead"
estimate: "8h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T6 — Normalize bounded FACEIT history pages

## Place in the sequence

- **Blocked by:** T1 — Verify FACEIT evidence and settle read policies
- **Blocks:** T9 — Collect player history with bounded retries
- **Wave:** 2 · Start after the required inputs are verified.
- **Lane:** Own lane.

## Why (user story)

> **As a** Viewer
> **I want** to see the last 30 completed CS2 matches summarized for each player and keep all five names visible if any history is missing
> **So that** I can compare all five players while watching the stream.
>
> — `spec.md §4, US-01, verbatim` · [Full text](../spec.md)

Implement a typed history port and provider adapter for explicit ranges, page checkpoints and verified profile, result and lifetime fields.

## Inlined context

> Authorize reads, resolve the last confirmed snapshot, schedule bounded work and compute summaries.
>
> — `sad.md §5, EBS, abridged` · [Full text](../sad.md)

> Traverse explicit time ranges until both windows are covered or history is exhausted. Split ranges when necessary. Deduplicate match IDs and use completion time. A pagination ceiling or unproven coverage produces unknowns.
>
> — `sad.md §8, Pagination, verbatim` · [Full text](../sad.md)

> S->>X: Retrieve bounded history and match statistics
>
> — `sad.md §6, US-05, runtime, abridged` · [Full text](../sad.md)

> Use the verified minimum for complete histories and mark unsupported fields unavailable.
>
> — `adr/0004-require-five-verified-metrics.md §Decision outcome, 0004, verbatim` · [Full text](../adr/0004-require-five-verified-metrics.md)

> Use the versioned list to give each player the same comparison basis for the match.
>
> — `adr/0005-freeze-the-verified-map-pool.md §Decision outcome, 0005, verbatim` · [Full text](../adr/0005-freeze-the-verified-map-pool.md)

> Show only public player data for the authorized channel's last confirmed snapshot under its current link. Verify zero cross-channel disclosures during channel switches, expired access and delayed responses. Keep private account data and credentials outside the viewer surface.
>
> — `spec.md §6.1, privacy, verbatim` · [Full text](../spec.md)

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

### AC-11 — Independent map window

> Given 42 completed CS2 matches in the last 30 days and an older match, the map section counts all 42 recent matches on maps in the pool, including the 12 outside the summary. It excludes the older match, CS:GO and ongoing games. If 16 of those matches were on Dust II with a mean Rating of 1,66, the entry reads DUS 16 1,66. A pool map with no games remains visible with 0 and —. The summary still uses only the latest 30 completed CS2 matches.
>
> — `spec.md §5, AC-11, verbatim` · [Full text](../spec.md)

## Checklist

- [ ] Add a failing regression case in `backend/tests/test_stats_history.py`.
- [ ] Implement a typed history port and provider adapter for explicit ranges, page checkpoints and verified profile, result and lifetime fields. Keep network calls outside transactions. `backend/app/statistics/history.py`, `backend/app/integrations/faceit/history.py`.
- [ ] Run the affected pytest suite and Ruff checks.

## Edge cases

| Case | Behaviour |
|---|---|
| Interrupted page | An interrupted page cannot prove a short history or an unplayed map. |

## Definition of Done

- [ ] Adapter tests exercise duplicated pages, range splitting, missing fields, timeout, throttling and an incomplete history without real credentials.
- [ ] Run the affected pytest suite and Ruff checks. Verify the inlined constraints.
