---
id: "T1"
title: "Verify FACEIT evidence and settle read policies"
layer: "docs"
deps: []
blocks: ["T4","T6"]
acs: ["AC-01","AC-08","AC-11"]
files_hint: ["docs/features/historical-team-stats/verification.md","docs/features/historical-team-stats/contracts/api-sync-report.md","docs/features/historical-team-stats/spec.md","docs/features/historical-team-stats/contracts/openapi.yaml"]
owner: "Tech Lead"
estimate: "4h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T1 — Verify FACEIT evidence and settle read policies

## Place in the sequence

- **Blocked by:** None
- **Blocks:** T4 — Aggregate map activity and lifetime totals · T6 — Normalize bounded FACEIT history pages
- **Wave:** 1 · Independent start.
- **Lane:** Serialize overlapping edits with T18.

## Why (user story)

> **As a** Viewer
> **I want** to see the last 30 completed CS2 matches summarized for each player and keep all five names visible if any history is missing
> **So that** I can compare all five players while watching the stream.
>
> — `spec.md §4, US-01, verbatim` · [Full text](../spec.md)

Check the pool, account totals and official metrics against sanitized evidence.

## Inlined context

> Authorize reads, resolve the last confirmed snapshot, schedule bounded work and compute summaries.
>
> — `sad.md §5, EBS, abridged` · [Full text](../sad.md)

> Freeze the verified matchmaking list and aliases at match start. Count completed CS2 matches over the inclusive preceding 30 days. Include all pool maps.
>
> — `sad.md §8, Map pool, verbatim` · [Full text](../sad.md)

> S-->>V: Report preparation
>
> — `sad.md §6, US-05, runtime, abridged` · [Full text](../sad.md)

> Use the verified minimum for complete histories and mark unsupported fields unavailable.
>
> — `adr/0004-require-five-verified-metrics.md §Decision outcome, 0004, verbatim` · [Full text](../adr/0004-require-five-verified-metrics.md)

> Use the versioned list to give each player the same comparison basis for the match.
>
> — `adr/0005-freeze-the-verified-map-pool.md §Decision outcome, 0005, verbatim` · [Full text](../adr/0005-freeze-the-verified-map-pool.md)

> Use Matches (CS2) only when the CS2 total is verified and the CS:GO count is unavailable.
>
> — `adr/0007-label-cs2-only-counts.md §Decision outcome, 0007, verbatim` · [Full text](../adr/0007-label-cs2-only-counts.md)

> - [ ] Which verified map IDs and short names constitute the current FACEIT CS2 matchmaking pool? Use a versioned list fixed at match start. — owner: Tech Lead, due: before implementation.
> - [ ] Verify the lifetime counts, map pool and availability of Rating and Swing. Wins, K/D/A, K/D, K/R and ADR are required for complete reference histories. Keep unsupported fields unavailable. — owner: Tech Lead, due: before implementation.
>
> — `spec.md §8, evidence gates, verbatim` · [Full text](../spec.md)

> Add the 429 branch for both reads. Confirm how the current channel quota is shared between roster and statistics and how the client handles Retry-After.
> Add a 503 branch for unavailable authorization checks. Clarify panel clearing and recovery after successful revalidation.
> Clarify invalid selections and stale tokens. The contract uses 403 without cards. During implementation, check that automatic FastAPI validation does not return its own 422.
>
> — `contracts/api-sync-report.md §Open questions, OQ-01–03, abridged` · [Full text](../contracts/api-sync-report.md)

> Show only public player data for the authorized channel's last confirmed snapshot under its current link. Verify zero cross-channel disclosures during channel switches, expired access and delayed responses. Keep private account data and credentials outside the viewer surface.
>
> — `spec.md §6.1, privacy, verbatim` · [Full text](../spec.md)

If a slice conflicts with the implementation, consult its linked source before proceeding.

## Data delta

No DB changes.

## API contract

- `GET /api/v1/channels/{channel_id}/historical-team-stats` with signed Twitch Bearer JWT. 200 absent, loading or published. Loading and published include link_token, faceit_match_id and generation. Published adds two ordered teams with team_position and team_name.
— `contracts/openapi.yaml §paths, getChannelStatsPublication, abridged` · [Full text](../contracts/openapi.yaml)

- `GET /api/v1/channels/{channel_id}/historical-team-stats/teams/{team_position}` with signed Twitch Bearer JWT. Send link_token, faceit_match_id and generation as required query parameters. 200 echoes context, team_position, gameplay_started_at, linked_faceit_player_id or null and five ordered players with faceit_player_id, nickname, avatar_url, country, elo, skill_level, recent, lifetime, metrics and maps.
— `contracts/openapi.yaml §paths, getChannelTeamStats, abridged` · [Full text](../contracts/openapi.yaml)

Use Cache-Control no-store and the top-level code and message envelope. Handle 401 matches.invalid_token with WWW-Authenticate, 403 matches.access_denied, 429 matches.roster_rate_limited with Retry-After, 500 matches.storage_read_failed and 503 matches.authorization_unavailable.
— `contracts/openapi.yaml §components.responses, viewer reads, abridged` · [Full text](../contracts/openapi.yaml)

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

- [ ] Review sanitized evidence and record the result in `docs/features/historical-team-stats/verification.md`.
- [ ] Check the pool, account totals and official metrics against sanitized evidence. Resolve quota, 503 recovery and stale selection behavior with the owners. Record confirmed decisions in the specification and sync report. Align the OpenAPI descriptions with those decisions before enabling the routes. `docs/features/historical-team-stats/verification.md`, `docs/features/historical-team-stats/contracts/api-sync-report.md`, `docs/features/historical-team-stats/spec.md`, `docs/features/historical-team-stats/contracts/openapi.yaml`.
- [ ] Check the evidence against the documented windows and mark any unresolved prerequisite as blocked.

## Edge cases

| Case | Behaviour |
|---|---|
| Unverified provider data | An unverified value stays unknown. Missing pool evidence blocks publication work. |

## Definition of Done

- [ ] A fixture audit verifies pool IDs and aliases, both game totals and metric provenance, with explicit owner decisions on all three read policies.
- [ ] Record unresolved evidence as a blocker and keep private data out of the report.
