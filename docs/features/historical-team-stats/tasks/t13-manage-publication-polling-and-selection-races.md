---
id: "T13"
title: "Manage publication polling and selection races"
layer: "ui"
deps: ["T12"]
blocks: ["T15","T16"]
acs: ["AC-05","AC-06","AC-06b","AC-09","AC-10"]
files_hint: ["extension/src/viewer/useRosterController.ts","extension/src/viewer/useStatsController.ts","extension/src/viewer/useStatsController.test.tsx"]
owner: "Frontend Lead"
estimate: "7h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T13 — Manage publication polling and selection races

## Place in the sequence

- **Blocked by:** T12 — Decode publication and selected-team responses
- **Blocks:** T15 — Integrate desktop edge panels · T16 — Integrate mobile team navigation
- **Wave:** 2 · Start after the required inputs are verified.
- **Lane:** Own lane.

## Why (user story)

> **As a** Viewer
> **I want** to open and close a team independently
> **So that** other viewers' choices do not interrupt my viewing.
>
> — `spec.md §4, US-04, verbatim` · [Full text](../spec.md)

Extend the existing roster controller with scoped publication and team state.

## Inlined context

> Existing roster controller plus selection-scoped team statistics state. Render shared cards inside TeamRosterList.
>
> — `sad.md §5, Viewer, abridged` · [Full text](../sad.md)

> Verify signed Twitch channel and viewer role. Resolve frozen membership and current link server-side in the same read as the statistics. Deny stale or foreign contexts.
>
> — `sad.md §8, Authorization, verbatim` · [Full text](../sad.md)

> V->>V: Discard the response
>
> — `sad.md §6, US-03, runtime, abridged` · [Full text](../sad.md)

> Keep the selected-team read for published snapshots. A separate channel-scoped availability projection exposes preparation and publication without changing the legacy roster response.
>
> — `adr/0002-separate-team-statistics-reads.md §Decision outcome, 0002, verbatim` · [Full text](../adr/0002-separate-team-statistics-reads.md)

> Freeze the first confirmed lineup and keep the last published snapshot through substitution, cancellation and completion. Clear on new confirmation, link or access change. Show match-level loading during preparation.
>
> — `adr/0008-publish-a-frozen-match-snapshot.md §Decision outcome, 0008, verbatim` · [Full text](../adr/0008-publish-a-frozen-match-snapshot.md)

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

> SCR-02 — Desktop first-team panel · DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, NEW: PlayerStatsCard, StatusNotice, RosterStatus
> default — Hover or activate the left trigger for position 1. Show the selected team only. AC-01, AC-03, AC-04.
> loading — Team read pending. Reserve five card positions. Show names only when verified for this exact selection. AC-01, SAD §6.
> default.switch — Activate the opposite trigger. Close this panel and open SCR-03. Discard the former response. AC-05, AC-09.
> empty.reset — New match or link change. Clear cards and return to publication state. AC-06.
> error — 429 or 500. Show an inline alert. Keep verified cards only for a valid matching snapshot. Otherwise show the alert alone.
> error.access — 401, 403, 503 or channel change. Clear the panel and go to SCR-08. AC-10.
>
> — `screens.md §SCR-02, default, loading, default.switch, empty.reset, error, error.access, abridged` · [Full text](../screens.md)

> SCR-03 — Desktop second-team panel · DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, NEW: PlayerStatsCard, StatusNotice, RosterStatus
> default — Hover or activate the right trigger for position 2. Show the selected team only. AC-01, AC-03, AC-04.
> loading — Team read pending. Reserve five card positions. Show names only when verified for this exact selection. AC-01, SAD §6.
> default.switch — Activate the opposite trigger. Close this panel and open SCR-02. Discard the former response. AC-05, AC-09.
> empty.reset — New match or link change. Clear cards and return to publication state. AC-06.
> error — 429 or 500. Show an inline alert. Keep verified cards only for a valid matching snapshot. Otherwise show the alert alone.
> error.access — 401, 403, 503 or channel change. Clear the panel and go to SCR-08. AC-10.
>
> — `screens.md §SCR-03, default, loading, default.switch, empty.reset, error, error.access, abridged` · [Full text](../screens.md)

> SCR-04 — Mobile roster view · ExtensionView, MobileRosterView, StatusNotice, RosterStatus
> default — Open extension with an authorized published snapshot. Show both team buttons, neither expanded. AC-01, AC-04.
> loading.match — Show one notice until all ten outcomes are final. AC-01, AC-06.
> error — 429 or 500. Show an inline alert and keep buttons only for a verified current publication.
> error.access — 401, 403, 503 or changed channel. Clear choices and use SCR-08. AC-10.
>
> — `screens.md §SCR-04, default, loading.match, error, error.access, abridged` · [Full text](../screens.md)

> SCR-05 — Mobile selected team · ExtensionView, MobileRosterView, TeamRosterList, NEW: PlayerStatsCard, StatusNotice, RosterStatus
> default — Tap a team button. Show the selected team only. AC-01, AC-03, AC-04.
> loading — Team read pending. Reserve five card positions. Show names only when verified for this exact selection. AC-01, SAD §6.
> default.switch — Tap the other team. Reset scroll to the first card. Discard the former response. AC-05, AC-09.
> empty.reset — New match or link change. Clear cards and return to publication state. AC-06.
> error — 429 or 500. Show an inline alert. Keep verified cards only for a valid matching snapshot. Otherwise show the alert alone.
> error.access — 401, 403, 503 or channel change. Clear the panel and go to SCR-08. AC-10.
>
> — `screens.md §SCR-05, default, loading, default.switch, empty.reset, error, error.access, abridged` · [Full text](../screens.md)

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

### AC-05 — Independent viewing across sessions

> When two viewers select different teams, closing one panel leaves the other viewer's selection intact.
>
> — `spec.md §5, AC-05, verbatim` · [Full text](../spec.md)

### AC-06 — Match changes

> After a confirmed match ends or is cancelled, all authorized viewers, including new arrivals, can still open either team from the last published snapshot. A room announcement alone does not replace it. When FACEIT confirms a new ongoing match with a complete roster, close the old panel, clear the selection and discard late data. Show loading until both new teams are ready, then offer both for a fresh selection. A link change clears the previous profile immediately.
>
> — `spec.md §5, AC-06, verbatim` · [Full text](../spec.md)

### AC-06b — Frozen lineup

> Freeze the original ten identities and team order at the first complete gameplay confirmation. Departures, returns and substitutions within that match leave the snapshot unchanged. Prepare history in advance when a candidate roster is known. Reconcile it with the confirmed lineup and match start before publishing. If collection fails permanently for a field, publish — for it alongside verified values.
>
> — `spec.md §5, AC-06b, verbatim` · [Full text](../spec.md)

### AC-09 — Switching teams

> Moving the pointer from a desktop team icon into its panel keeps the panel open. Leaving both closes it. On mobile the viewer can dismiss the panel or switch teams. If results arrive after a switch, the visible cards still belong to the selected team.
>
> — `spec.md §5, AC-09, verbatim` · [Full text](../spec.md)

### AC-10 — Viewer authorization

> A viewer can inspect the current team's statistics only within the authorized channel. Selecting a team cannot change the broadcaster's linked profile or the shared match. On access expiry or channel change, immediately close the panel, clear its selection and discard late results from the previous access context.
>
> — `spec.md §5, AC-10, verbatim` · [Full text](../spec.md)

## Checklist

- [ ] Add a failing regression case in `extension/src/viewer/useStatsController.test.tsx`.
- [ ] Extend the existing roster controller with scoped publication and team state. Poll every three seconds and invalidate pending results on switch, close or context change. `extension/src/viewer/useRosterController.ts`, `extension/src/viewer/useStatsController.ts`.
- [ ] Run the affected Vitest suite, TypeScript checks and ESLint.

## Edge cases

| Case | Behaviour |
|---|---|
| Match completion or HTTP 500 | A completed live roster must not erase a published snapshot. Retain verified cards on 500 only while access and snapshot remain valid. |

## Definition of Done

- [ ] Hook tests verify one in-flight read per selection, independent viewers, late responses, retry timing and immediate access clearing.
- [ ] Run the affected Vitest suite, TypeScript checks and ESLint. Verify the inlined constraints.
