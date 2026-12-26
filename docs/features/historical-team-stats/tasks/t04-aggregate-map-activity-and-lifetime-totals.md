---
id: "T4"
title: "Aggregate map activity and lifetime totals"
layer: "domain"
deps: ["T1"]
blocks: ["T7","T9"]
acs: ["AC-01","AC-08","AC-11"]
files_hint: ["backend/app/statistics/maps.py","backend/tests/test_stats_maps.py"]
owner: "Backend Lead"
estimate: "5h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T4 — Aggregate map activity and lifetime totals

## Place in the sequence

- **Blocked by:** T1 — Verify FACEIT evidence and settle read policies
- **Blocks:** T7 — Freeze lineups and reconcile channel links · T9 — Collect player history with bounded retries
- **Wave:** 2 · Start after the required inputs are verified.
- **Lane:** Own lane.

## Why (user story)

> **As a** Viewer
> **I want** to see the last 30 completed CS2 matches summarized for each player and keep all five names visible if any history is missing
> **So that** I can compare all five players while watching the stream.
>
> — `spec.md §4, US-01, verbatim` · [Full text](../spec.md)

Use the versioned pool and a separate inclusive 30-day interval.

## Inlined context

> Authorize reads, resolve the last confirmed snapshot, schedule bounded work and compute summaries.
>
> — `sad.md §5, EBS, abridged` · [Full text](../sad.md)

> Freeze the verified matchmaking list and aliases at match start. Count completed CS2 matches over the inclusive preceding 30 days. Include all pool maps.
>
> — `sad.md §8, Map pool, verbatim` · [Full text](../sad.md)

> V->>V: Show count and average available Rating
>
> — `sad.md §6, US-01, runtime, abridged` · [Full text](../sad.md)

> Use the versioned list to give each player the same comparison basis for the match.
>
> — `adr/0005-freeze-the-verified-map-pool.md §Decision outcome, 0005, verbatim` · [Full text](../adr/0005-freeze-the-verified-map-pool.md)

> Use Matches (CS2) only when the CS2 total is verified and the CS:GO count is unavailable.
>
> — `adr/0007-label-cs2-only-counts.md §Decision outcome, 0007, verbatim` · [Full text](../adr/0007-label-cs2-only-counts.md)

> **Calculation policy.** Wins is the percentage of known outcomes won. Average kills, deaths and assists separately for K/D/A. Average the individual match ratios for K/D and K/R and individual match ADR. Use verified per-match values or compute from kills, deaths, rounds and damage. Exclude undefined ratios with zero denominators. Average available official Rating and Swing values independently. Never infer them from Elo or kills. Keep full precision until presentation. Use the example's decimal comma, integer K/D/A, two decimal places for ratios, Rating and signed Swing, one for ADR and whole percentages for Wins. Use the same Rating rule for each map. Mark empty samples with —.
>
> — `sad.md §8, calculation policy, verbatim` · [Full text](../sad.md)

If a slice conflicts with the implementation, consult its linked source before proceeding.

## Data delta

No DB changes.

## API contract

Internal — no API surface.

## Acceptance criteria

### AC-01 — Desktop team comparison

> Given a confirmed five-player team and complete history, when a viewer hovers over its team icon, the panel shows all five cards in roster order. Each card shows the avatar, country flag, nickname, Elo, skill level, linked-player indicator where applicable, five recent results, a map breakdown and a separate statistics strip. The Last 30 days section lists the full FACEIT CS2 matchmaking pool fixed at match start, using a common window from exactly 30 days before the current match start through that start, including both boundaries. Each entry shows its short name, the number of completed matches on that map and their average FACEIT Rating, for example DUS 16 1,66. A map with no matches shows 0 and —. The strip labels the Last 30 matches and displays Wins, Rating, Swing, K/D/A, K/D, K/R and ADR in that order. The combined account-wide CS2 and CS:GO match count appears beside the strip as Matches. If the CS:GO count cannot be verified, show the verified lifetime CS2 count as Matches (CS2). If neither the combined count nor the CS2 count is verified, show —. All values are visible without hovering over individual players. Both teams become selectable together only after all ten cards have reached a final outcome. Until then show a match-level loading status without team cards.
>
> — `spec.md §5, AC-01, verbatim` · [Full text](../spec.md)

### AC-08 — Missing history error

> When one player has no history or a lookup fails, all five names remain visible. Other players retain their available figures. Keep unavailable fields visible as — and display measured zeros as zero. Missing records never expand the recent summary beyond the latest 30 matches. An unknown map count displays —, while a confirmed absence of matches displays 0. Give every contributing match equal weight. Average per-match K/D, K/R, ADR, K/D/A components, Rating and Swing. Wins is the share of wins among known outcomes. For a verified match window with missing individual values, calculate each aggregate from the matches with the required data and show its contributing match count. If none contribute, show —. For example, 16 matches on Dust II with 14 ratings produce a map count of 16 and an average based on 14 ratings.
>
> — `spec.md §5, AC-08, verbatim` · [Full text](../spec.md)

### AC-11 — Independent map window

> Given 42 completed CS2 matches in the last 30 days and an older match, the map section counts all 42 recent matches on maps in the pool, including the 12 outside the summary. It excludes the older match, CS:GO and ongoing games. If 16 of those matches were on Dust II with a mean Rating of 1,66, the entry reads DUS 16 1,66. A pool map with no games remains visible with 0 and —. The summary still uses only the latest 30 completed CS2 matches.
>
> — `spec.md §5, AC-11, verbatim` · [Full text](../spec.md)

## Checklist

- [ ] Add a failing regression case in `backend/tests/test_stats_maps.py`.
- [ ] Use the versioned pool and a separate inclusive 30-day interval. Return per-map counts and Rating samples along with separate verified lifetime totals. `backend/app/statistics/maps.py`.
- [ ] Run the affected pytest suite and Ruff checks.

## Edge cases

| Case | Behaviour |
|---|---|
| Incomplete map coverage | Unproven coverage yields unknown counts. Zero requires verified absence. |

## Definition of Done

- [ ] Unit tests cover both boundaries, 42 matches, 16 Dust II games with 14 ratings, unplayed maps and CS2-only fallback.
- [ ] Run the affected pytest suite and Ruff checks. Verify the inlined constraints.
