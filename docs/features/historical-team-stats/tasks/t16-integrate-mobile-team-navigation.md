---
id: "T16"
title: "Integrate mobile team navigation"
layer: "ui"
deps: ["T13","T14"]
blocks: ["T18"]
acs: ["AC-02","AC-03","AC-04","AC-05","AC-06","AC-06b","AC-07","AC-08","AC-09","AC-10","AC-11"]
files_hint: ["extension/src/viewer/MobileRosterView.tsx","extension/src/viewer/MobileRosterView.module.css","extension/src/viewer/MobileRosterView.test.tsx","extension/src/viewer/RosterStatus.tsx"]
owner: "Frontend Lead"
estimate: "5h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T16 — Integrate mobile team navigation

## Place in the sequence

- **Blocked by:** T13 — Manage publication polling and selection races · T14 — Render the shared historical player card
- **Blocks:** T18 — Measure both viewer journeys and visual fidelity
- **Wave:** 3 · Start after the required inputs are verified.
- **Lane:** Serialize overlapping edits with T15.

## Why (user story)

> **As a** Viewer
> **I want** to select a team and scroll through its cards
> **So that** I can inspect every player on a small screen.
>
> — `spec.md §4, US-03, verbatim` · [Full text](../spec.md)

Connect mobile team choices and the shared card list.

## Inlined context

> Existing roster controller plus selection-scoped team statistics state. Render shared cards inside TeamRosterList.
>
> — `sad.md §5, Viewer, abridged` · [Full text](../sad.md)

> Verify signed Twitch channel and viewer role. Resolve frozen membership and current link server-side in the same read as the statistics. Deny stale or foreign contexts.
>
> — `sad.md §8, Authorization, verbatim` · [Full text](../sad.md)

> V-->>U: Return to SCR-04
>
> — `sad.md §6, US-03, runtime, abridged` · [Full text](../sad.md)

> Reuse both delivery surfaces and the existing EBS lifecycle.
>
> — `adr/0001-extend-existing-twitch-surfaces.md §Decision outcome, 0001, verbatim` · [Full text](../adr/0001-extend-existing-twitch-surfaces.md)

> Freeze the first confirmed lineup and keep the last published snapshot through substitution, cancellation and completion. Clear on new confirmation, link or access change. Show match-level loading during preparation.
>
> — `adr/0008-publish-a-frozen-match-snapshot.md §Decision outcome, 0008, verbatim` · [Full text](../adr/0008-publish-a-frozen-match-snapshot.md)

> Panel response  ·  p95 ≤ 500 ms  ·  Time from hover or tap to visible five-card roster and from dismissal to closure with a published snapshot across 10 concurrent viewer sessions
> Match changes  ·  p95 ≤ 10 s  ·  Measure from confirmation of a new match to disappearance of old cards in open sessions. Clear on link or access change immediately.
>
> — `spec.md §6, viewer targets, abridged` · [Full text](../spec.md)

> Use shared CSS tokens for colors, typography and spacing.
>
> — `screens.md §Source, tokens, abridged` · [Full text](../screens.md)

> SCR-04 — Mobile roster view · ExtensionView, MobileRosterView, StatusNotice, RosterStatus
> default — Open extension with an authorized published snapshot. Show both team buttons, neither expanded. AC-01, AC-04.
> loading.entry — Await authorization or the first publication read.
> loading.match — Show one notice until all ten outcomes are final. AC-01, AC-06.
> empty — Absent publication. Show brief status. Hide the view when the host closes it. AC-06.
> success.published — Offer both teams together. Tap either to open SCR-05. AC-04.
> error — 429 or 500. Show an inline alert and keep buttons only for a verified current publication.
> error.access — 401, 403, 503 or changed channel. Clear choices and use SCR-08. AC-10.
>
> — `screens.md §SCR-04, default, loading.entry, loading.match, empty, success.published, error, error.access, abridged` · [Full text](../screens.md)

> SCR-05 — Mobile selected team · ExtensionView, MobileRosterView, TeamRosterList, NEW: PlayerStatsCard, StatusNotice, RosterStatus
> default — Tap a team button. Show the selected team only. AC-01, AC-03, AC-04.
> default.scroll — Scroll vertically to the fifth card with both team controls reachable. AC-04.
> loading — Team read pending. Reserve five card positions. Show names only when verified for this exact selection. AC-01, SAD §6.
> success.complete — Five final cards in roster order. Apply CARD-A and the shared rules. AC-01, AC-02, AC-11.
> success.partial — Short history or unavailable fields. Keep five names and all metric slots. Apply CARD-B where needed. AC-07, AC-08.
> success.retained — Same publication after substitution, match end or cancellation. Keep the current selection. AC-06, AC-06b.
> default.switch — Tap the other team. Reset scroll to the first card. Discard the former response. AC-05, AC-09.
> empty.closed — Tap the active team or Close team list. Restore focus to the selected button in SCR-04. AC-05, AC-09.
> empty.reset — New match or link change. Clear cards and return to publication state. AC-06.
> error — 429 or 500. Show an inline alert. Keep verified cards only for a valid matching snapshot. Otherwise show the alert alone.
> error.access — 401, 403, 503 or channel change. Clear the panel and go to SCR-08. AC-10.
>
> — `screens.md §SCR-05, default, default.scroll, loading, success.complete, success.partial, success.retained, default.switch, empty.closed, empty.reset, error, error.access, abridged` · [Full text](../screens.md)

> SCR-08 — Denied roster access · RosterStatus, StatusNotice, ExtensionView, MobileRosterView, DesktopRosterOverlay
> default — Access expired or channel changed. Clear cards, team controls, selection and pending results before rendering any notice. AC-10.
> loading — Check the replacement authorization. Ignore all prior responses. AC-10.
> empty — Hidden host or desktop without native highlight. Keep the surface clear.
> error — 401 or 403. Show a safe authorization or access notice. No channel or player details. AC-10.
> error.unavailable — 503. Show temporary authorization failure until access can be verified.
> success — Fresh authorized context. Read publication and return to SCR-01 or SCR-04 with no selection. AC-10.
>
> — `screens.md §SCR-08, default, loading, empty, error, error.unavailable, success, abridged` · [Full text](../screens.md)

> **Player card reference.** Use the [owner's FACEIT room screenshot](../../../design-concepts/faceit-room-player-card.png) as the primary reference for each card on desktop and mobile. The original measures 503 × 246 px. Use its proportions as a guide, with the extension's own styling. The generated concept guides the surrounding Twitch layout.
> Keep the card compact, with a dark surface, rounded corners and subtle dividers. Place the avatar at the upper left beside the flag, bold nickname, Elo and skill level. Put the map grid beneath the profile, with each short name, match count and average Rating grouped together. Aim for four maps per row at the reference width. Wrap on narrower surfaces.
> Place the lifetime Matches counter in its own lower-left column. Align the Last 30 matches heading and the five recent results above the metric strip, with the newest result at the right. Use readable W/L/D/— labels alongside color. Align values above labels and show contributing counts. Preserve the Linked player marker where applicable. The screenshot's role, badges and rank are illustrative. Use only the fields available in the contract.
>
> — `screens.md §Shared player cards, FACEIT reference, abridged` · [Full text](../screens.md)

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

### AC-02 — Historical window invariant

> Given 31 distinct completed CS2 matches, a duplicate record and one ongoing match, the seven recent metrics use only the newest 30 completed matches. The ongoing match and the oldest completed match contribute nothing to those metrics. A duplicated match counts only once. All players share the current match start as the reference time. Reopening the panel, switching teams or a subsequent roster change does not advance the reference time or refresh completed statistics.
>
> � `spec.md �5, AC-02, verbatim` � [Full text](../spec.md)

### AC-03 — Linked player

> When the selected team includes the linked player, only that card carries the linked-player highlight. A matching nickname alone does not qualify a player for this highlight.
>
> — `spec.md §5, AC-03, verbatim` · [Full text](../spec.md)

### AC-04 — Mobile selection

> When the viewer selects a team on mobile, the same five cards appear in a vertical list. The viewer can scroll to the last card and switch teams without opening individual cards.
>
> — `spec.md §5, AC-04, verbatim` · [Full text](../spec.md)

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
> � `spec.md �5, AC-06b, verbatim` � [Full text](../spec.md)

### AC-07 — Short history

> Given a player with 12 completed matches, the recent summary uses all 12. The recent results show the newest five distinct completed CS2 matches from the same history, or all available results if fewer than five exist. Show these results left to right from oldest to newest. Use W for a win, L for a loss, D for a draw and — for an unknown outcome. Keep unknown outcomes in their original positions. A short history never removes a player from the roster. Use a shorter sample only when the history is confirmed complete. If retrieval stops after 12 of 30 matches, show only independently verified fields and mark unverified aggregates with —.
>
> � `spec.md �5, AC-07, verbatim` � [Full text](../spec.md)

### AC-08 — Missing history error

> When one player has no history or a lookup fails, all five names remain visible. Other players retain their available figures. Keep unavailable fields visible as — and display measured zeros as zero. Missing records never expand the recent summary beyond the latest 30 matches. An unknown map count displays —, while a confirmed absence of matches displays 0. Give every contributing match equal weight. Average per-match K/D, K/R, ADR, K/D/A components, Rating and Swing. Wins is the share of wins among known outcomes. For a verified match window with missing individual values, calculate each aggregate from the matches with the required data and show its contributing match count. If none contribute, show —. For example, 16 matches on Dust II with 14 ratings produce a map count of 16 and an average based on 14 ratings.
>
> � `spec.md �5, AC-08, verbatim` � [Full text](../spec.md)

### AC-09 — Switching teams

> Moving the pointer from a desktop team icon into its panel keeps the panel open. Leaving both closes it. On mobile the viewer can dismiss the panel or switch teams. If results arrive after a switch, the visible cards still belong to the selected team.
>
> — `spec.md §5, AC-09, verbatim` · [Full text](../spec.md)

### AC-10 — Viewer authorization

> A viewer can inspect the current team's statistics only within the authorized channel. Selecting a team cannot change the broadcaster's linked profile or the shared match. On access expiry or channel change, immediately close the panel, clear its selection and discard late results from the previous access context.
>
> — `spec.md §5, AC-10, verbatim` · [Full text](../spec.md)

### AC-11 — Independent map window

> Given 42 completed CS2 matches in the last 30 days and an older match, the map section counts all 42 recent matches on maps in the pool, including the 12 outside the summary. It excludes the older match, CS:GO and ongoing games. If 16 of those matches were on Dust II with a mean Rating of 1,66, the entry reads DUS 16 1,66. A pool map with no games remains visible with 0 and —. The summary still uses only the latest 30 completed CS2 matches.
>
> � `spec.md �5, AC-11, verbatim` � [Full text](../spec.md)

## Checklist

- [ ] Add a failing regression case in `extension/src/viewer/MobileRosterView.test.tsx`.
- [ ] Connect mobile team choices and the shared card list. Keep selectors reachable during scrolling and restore focus on dismissal. `extension/src/viewer/MobileRosterView.tsx`, `extension/src/viewer/MobileRosterView.module.css`, `extension/src/viewer/RosterStatus.tsx`.
- [ ] Run the affected Vitest suite, TypeScript checks and ESLint.

## Edge cases

| Case | Behaviour |
|---|---|
| Late mobile response | A delayed former selection cannot replace the current list. Reopening starts with both teams closed. |

## Definition of Done

- [ ] Mobile tests reach the fifth card, switch during a pending read, dismiss the list and verify clearing on access loss.
- [ ] Run the affected Vitest suite, TypeScript checks and ESLint. Verify the inlined constraints.
