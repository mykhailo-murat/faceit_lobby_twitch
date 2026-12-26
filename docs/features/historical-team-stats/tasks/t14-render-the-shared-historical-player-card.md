---
id: "T14"
title: "Render the shared historical player card"
layer: "ui"
deps: ["T12"]
blocks: ["T15","T16"]
acs: ["AC-01","AC-02","AC-03","AC-06b","AC-07","AC-08","AC-11"]
files_hint: ["extension/src/viewer/PlayerStatsCard.tsx","extension/src/viewer/PlayerStatsCard.module.css","extension/src/viewer/TeamRosterList.tsx","extension/src/viewer/PlayerStatsCard.test.tsx","docs/design-system.md","extension/src/viewer/TeamRosterList.module.css"]
owner: "Frontend Lead"
estimate: "8h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T14 — Render the shared historical player card

## Place in the sequence

- **Blocked by:** T12 — Decode publication and selected-team responses
- **Blocks:** T15 — Integrate desktop edge panels · T16 — Integrate mobile team navigation
- **Wave:** 2 · Start after the required inputs are verified.
- **Lane:** Own lane.

## Why (user story)

> **As a** Viewer
> **I want** to see the last 30 completed CS2 matches summarized for each player and keep all five names visible if any history is missing
> **So that** I can compare all five players while watching the stream.
>
> — `spec.md §4, US-01, verbatim` · [Full text](../spec.md)

Build PlayerStatsCard inside TeamRosterList.

## Inlined context

> Existing roster controller plus selection-scoped team statistics state. Render shared cards inside TeamRosterList.
>
> — `sad.md §5, Viewer, abridged` · [Full text](../sad.md)

> Use the latest 30 distinct completed CS2 matches or confirmed shorter history. Give each match equal weight. Show contributing counts.
>
> — `sad.md §8, Aggregation, verbatim` · [Full text](../sad.md)

> V->>V: Show the five latest results from oldest to newest
>
> — `sad.md §6, US-01, runtime, abridged` · [Full text](../sad.md)

> Use the verified minimum for complete histories and mark unsupported fields unavailable.
>
> — `adr/0004-require-five-verified-metrics.md §Decision outcome, 0004, verbatim` · [Full text](../adr/0004-require-five-verified-metrics.md)

> Average verified per-match values and report their sample counts.
>
> — `adr/0006-weight-each-match-equally.md §Decision outcome, 0006, verbatim` · [Full text](../adr/0006-weight-each-match-equally.md)

> Use Matches (CS2) only when the CS2 total is verified and the CS:GO count is unavailable.
>
> — `adr/0007-label-cs2-only-counts.md §Decision outcome, 0007, verbatim` · [Full text](../adr/0007-label-cs2-only-counts.md)

> Use shared CSS tokens for colors, typography and spacing.
>
> — `screens.md §Source, tokens, abridged` · [Full text](../screens.md)

> SCR-02 — Desktop first-team panel · DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, NEW: PlayerStatsCard, StatusNotice
> default — Hover or activate the left trigger for position 1. Show the selected team only. AC-01, AC-03, AC-04.
> loading — Team read pending. Reserve five card positions. Show names only when verified for this exact selection. AC-01, SAD §6.
> success.complete — Five final cards in roster order. Apply CARD-A and the shared rules. AC-01, AC-02, AC-11.
> success.partial — Short history or unavailable fields. Keep five names and all metric slots. Apply CARD-B where needed. AC-07, AC-08.
>
> — `screens.md §SCR-02, default, loading, success.complete, success.partial, abridged` · [Full text](../screens.md)

> SCR-03 — Desktop second-team panel · DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, NEW: PlayerStatsCard, StatusNotice
> default — Hover or activate the right trigger for position 2. Show the selected team only. AC-01, AC-03, AC-04.
> loading — Team read pending. Reserve five card positions. Show names only when verified for this exact selection. AC-01, SAD §6.
> success.complete — Five final cards in roster order. Apply CARD-A and the shared rules. AC-01, AC-02, AC-11.
> success.partial — Short history or unavailable fields. Keep five names and all metric slots. Apply CARD-B where needed. AC-07, AC-08.
>
> — `screens.md §SCR-03, default, loading, success.complete, success.partial, abridged` · [Full text](../screens.md)

> SCR-05 — Mobile selected team · ExtensionView, MobileRosterView, TeamRosterList, NEW: PlayerStatsCard, StatusNotice
> default — Tap a team button. Show the selected team only. AC-01, AC-03, AC-04.
> loading — Team read pending. Reserve five card positions. Show names only when verified for this exact selection. AC-01, SAD §6.
> success.complete — Five final cards in roster order. Apply CARD-A and the shared rules. AC-01, AC-02, AC-11.
> success.partial — Short history or unavailable fields. Keep five names and all metric slots. Apply CARD-B where needed. AC-07, AC-08.
>
> — `screens.md §SCR-05, default, loading, success.complete, success.partial, abridged` · [Full text](../screens.md)

> **Player card reference.** Use the [owner's FACEIT room screenshot](../../../design-concepts/faceit-room-player-card.png) as the primary reference for each card on desktop and mobile. The original measures 503 × 246 px. Use its proportions as a guide, with the extension's own styling. The generated concept guides the surrounding Twitch layout.
> Keep the card compact, with a dark surface, rounded corners and subtle dividers. Place the avatar at the upper left beside the flag, bold nickname, Elo and skill level. Put the map grid beneath the profile, with each short name, match count and average Rating grouped together. Aim for four maps per row at the reference width. Wrap on narrower surfaces.
> Place the lifetime Matches counter in its own lower-left column. Align the Last 30 matches heading and the five recent results above the metric strip, with the newest result at the right. Use readable W/L/D/— labels alongside color. Align values above labels and show contributing counts. Preserve the Linked player marker where applicable. The screenshot's role, badges and rank are illustrative. Use only the fields available in the contract.
>
> — `screens.md §Shared player cards, FACEIT reference, abridged` · [Full text](../screens.md)

If a slice conflicts with the implementation, consult its linked source before proceeding.

## Data delta

No DB changes.

## API contract

- `GET /api/v1/channels/{channel_id}/historical-team-stats/teams/{team_position}` with signed Twitch Bearer JWT. Send link_token, faceit_match_id and generation as required query parameters. 200 echoes context, team_position, gameplay_started_at, linked_faceit_player_id or null and five ordered players with faceit_player_id, nickname, avatar_url, country, elo, skill_level, recent, lifetime, metrics and maps.
— `contracts/openapi.yaml §paths, getChannelTeamStats, abridged` · [Full text](../contracts/openapi.yaml)

Use Cache-Control no-store and the top-level code and message envelope. Handle 401 matches.invalid_token with WWW-Authenticate, 403 matches.access_denied, 429 matches.roster_rate_limited with Retry-After, 500 matches.storage_read_failed and 503 matches.authorization_unavailable.
— `contracts/openapi.yaml §components.responses, viewer reads, abridged` · [Full text](../contracts/openapi.yaml)

## Acceptance criteria

### AC-01 — Desktop team comparison

> Given a confirmed five-player team and complete history, when a viewer hovers over its team icon, the panel shows all five cards in roster order. Each card shows the avatar, country flag, nickname, Elo, skill level, linked-player indicator where applicable, five recent results, a map breakdown and a separate statistics strip. The Last 30 days section lists the full FACEIT CS2 matchmaking pool fixed at match start, using a common window from exactly 30 days before the current match start through that start, including both boundaries. Each entry shows its short name, the number of completed matches on that map and their average FACEIT Rating, for example DUS 16 1,66. A map with no matches shows 0 and —. The strip labels the Last 30 matches and displays Wins, Rating, Swing, K/D/A, K/D, K/R and ADR in that order. The combined account-wide CS2 and CS:GO match count appears beside the strip as Matches. If the CS:GO count cannot be verified, show the verified lifetime CS2 count as Matches (CS2). If neither the combined count nor the CS2 count is verified, show —. All values are visible without hovering over individual players. Both teams become selectable together only after all ten cards have reached a final outcome. Until then show a match-level loading status without team cards.
>
> — `spec.md §5, AC-01, verbatim` · [Full text](../spec.md)

### AC-02 — Historical window invariant

> Given 31 distinct completed CS2 matches, a duplicate record and one ongoing match, the seven recent metrics use only the newest 30 completed matches. The ongoing match and the oldest completed match contribute nothing to those metrics. A duplicated match counts only once. All players share the current match start as the reference time. Reopening the panel, switching teams or a subsequent roster change does not advance the reference time or refresh completed statistics.
>
> — `spec.md §5, AC-02, verbatim` · [Full text](../spec.md)

### AC-03 — Linked player

> When the selected team includes the linked player, only that card carries the linked-player highlight. A matching nickname alone does not qualify a player for this highlight.
>
> — `spec.md §5, AC-03, verbatim` · [Full text](../spec.md)

### AC-06b — Frozen lineup

> Freeze the original ten identities and team order at the first complete gameplay confirmation. Departures, returns and substitutions within that match leave the snapshot unchanged. Prepare history in advance when a candidate roster is known. Reconcile it with the confirmed lineup and match start before publishing. If collection fails permanently for a field, publish — for it alongside verified values.
>
> — `spec.md §5, AC-06b, verbatim` · [Full text](../spec.md)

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

- [ ] Add a failing regression case in `extension/src/viewer/PlayerStatsCard.test.tsx`.
- [ ] Build PlayerStatsCard inside TeamRosterList. Follow the owner screenshot for profile, map grid, lower-left Matches and the statistics strip. Register the component in the design system. Keep the linked identity visible and show separate contributing counts for all three K/D/A components. `extension/src/viewer/PlayerStatsCard.tsx`, `extension/src/viewer/PlayerStatsCard.module.css`, `extension/src/viewer/TeamRosterList.tsx`, `docs/design-system.md`, `extension/src/viewer/TeamRosterList.module.css`.
- [ ] Run the affected Vitest suite, TypeScript checks and ESLint.

## Edge cases

| Case | Behaviour |
|---|---|
| Nickname collision or missing value | A nickname collision never marks another player. Keep unavailable fields visible. |

## Definition of Done

- [ ] Component tests verify field order, formatting, sample counts, linked identity, unknown values, measured zeros and the full map pool.
- [ ] Run the affected Vitest suite, TypeScript checks and ESLint. Verify the inlined constraints.
