---
id: "T12"
title: "Decode publication and selected-team responses"
layer: "ui"
deps: []
blocks: ["T13","T14"]
acs: ["AC-01","AC-03","AC-10"]
files_hint: ["extension/src/viewer/statsApi.ts","extension/src/viewer/statsApi.test.ts"]
owner: "Frontend Lead"
estimate: "6h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T12 — Decode publication and selected-team responses

## Place in the sequence

- **Blocked by:** None
- **Blocks:** T13 — Manage publication polling and selection races · T14 — Render the shared historical player card
- **Wave:** 1 · Independent start.
- **Lane:** Own lane.

## Why (user story)

> **As a** Broadcaster
> **I want** the cards to follow my linked profile's last confirmed match automatically
> **So that** viewers can inspect the confirmed lineup until a new game starts.
>
> — `spec.md §4, US-05, verbatim` · [Full text](../spec.md)

Extend the viewer API client with strict typed decoders and abortable requests.

## Inlined context

> Existing roster controller plus selection-scoped team statistics state. Render shared cards inside TeamRosterList.
>
> — `sad.md §5, Viewer, abridged` · [Full text](../sad.md)

> Verify signed Twitch channel and viewer role. Resolve frozen membership and current link server-side in the same read as the statistics. Deny stale or foreign contexts.
>
> — `sad.md §8, Authorization, verbatim` · [Full text](../sad.md)

> V-->>U: Display five cards without further interaction
>
> — `sad.md §6, US-01, runtime, abridged` · [Full text](../sad.md)

> Keep the selected-team read for published snapshots. A separate channel-scoped availability projection exposes preparation and publication without changing the legacy roster response.
>
> — `adr/0002-separate-team-statistics-reads.md §Decision outcome, 0002, verbatim` · [Full text](../adr/0002-separate-team-statistics-reads.md)

> Show only public player data for the authorized channel's last confirmed snapshot under its current link. Verify zero cross-channel disclosures during channel switches, expired access and delayed responses. Keep private account data and credentials outside the viewer surface.
>
> — `spec.md §6.1, privacy, verbatim` · [Full text](../spec.md)

> Use shared CSS tokens for colors, typography and spacing.
>
> — `screens.md §Source, tokens, abridged` · [Full text](../screens.md)

> SCR-01 — Desktop viewer overlay · DesktopRosterOverlay, TeamEdgeTrigger, StatusNotice, RosterStatus
> default — Authorized published snapshot. Show two collapsed, named triggers at the vertical midpoint of opposite video edges. AC-01, AC-06.
> loading.match — Publication loading. Show one compact status above the video with no team controls. AC-01, AC-06.
> error — Publication 429 or 500. Show retry or unavailable status during native Twitch highlight. Keep controls only for a verified current snapshot.
> error.access — 401, 403, 503 or invalidated channel. Clear the overlay and use SCR-08. AC-10.
>
> — `screens.md §SCR-01, default, loading.match, error, error.access, abridged` · [Full text](../screens.md)

> SCR-04 — Mobile roster view · ExtensionView, MobileRosterView, StatusNotice, RosterStatus
> default — Open extension with an authorized published snapshot. Show both team buttons, neither expanded. AC-01, AC-04.
> loading.match — Show one notice until all ten outcomes are final. AC-01, AC-06.
> error — 429 or 500. Show an inline alert and keep buttons only for a verified current publication.
> error.access — 401, 403, 503 or changed channel. Clear choices and use SCR-08. AC-10.
>
> — `screens.md §SCR-04, default, loading.match, error, error.access, abridged` · [Full text](../screens.md)

> SCR-08 — Denied roster access · RosterStatus, StatusNotice, ExtensionView, MobileRosterView, DesktopRosterOverlay
> default — Access expired or channel changed. Clear cards, team controls, selection and pending results before rendering any notice. AC-10.
> loading — Check the replacement authorization. Ignore all prior responses. AC-10.
> error — 401 or 403. Show a safe authorization or access notice. No channel or player details. AC-10.
> success — Fresh authorized context. Read publication and return to SCR-01 or SCR-04 with no selection. AC-10.
>
> — `screens.md §SCR-08, default, loading, error, success, abridged` · [Full text](../screens.md)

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

### AC-03 — Linked player

> When the selected team includes the linked player, only that card carries the linked-player highlight. A matching nickname alone does not qualify a player for this highlight.
>
> — `spec.md §5, AC-03, verbatim` · [Full text](../spec.md)

### AC-10 — Viewer authorization

> A viewer can inspect the current team's statistics only within the authorized channel. Selecting a team cannot change the broadcaster's linked profile or the shared match. On access expiry or channel change, immediately close the panel, clear its selection and discard late results from the previous access context.
>
> — `spec.md §5, AC-10, verbatim` · [Full text](../spec.md)

## Checklist

- [ ] Add a failing regression case in `extension/src/viewer/statsApi.test.ts`.
- [ ] Extend the viewer API client with strict typed decoders and abortable requests. Preserve existing roster types and use the signed channel context. Use the existing viewer API transport and status conventions. `extension/src/viewer/statsApi.ts`.
- [ ] Run the affected Vitest suite, TypeScript checks and ESLint.

## Edge cases

| Case | Behaviour |
|---|---|
| Malformed response | An invalid payload cannot replace verified data. Respect Retry-After. |

## Definition of Done

- [ ] Client tests reject malformed samples, duplicate players, stale context and foreign teams and preserve valid partial cards.
- [ ] Run the affected Vitest suite, TypeScript checks and ESLint. Verify the inlined constraints.
