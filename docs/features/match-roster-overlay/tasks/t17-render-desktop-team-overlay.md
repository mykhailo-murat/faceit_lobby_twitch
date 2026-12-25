---
id: "T17"
title: "Render desktop edge icons, five-player panels and requested status"
layer: "ui"
deps: ["T16"]
blocks: ["T18", "T20", "T40"]
acs: ["AC-01", "AC-01b", "AC-02", "AC-03", "AC-03b", "AC-05", "AC-06", "AC-07", "AC-11", "AC-12", "AC-12b"]
files_hint: ["extension/src/viewer/DesktopRosterOverlay.tsx", "extension/src/viewer/DesktopRosterOverlay.module.css", "extension/src/viewer/TeamEdgeTrigger.tsx", "extension/src/viewer/TeamRosterList.tsx", "extension/src/viewer/TeamRosterList.module.css", "extension/src/viewer/RosterStatus.tsx", "extension/src/viewer/RosterStatus.module.css", "extension/src/shared/ui/StatusNotice.tsx", "extension/src/shared/ui/StatusNotice.module.css", "extension/src/config/StatusNotice.tsx", "extension/src/viewer/main.tsx", "extension/src/viewer/DesktopRosterOverlay.test.tsx", "extension/src/viewer/RosterStatus.test.tsx"]
owner: "Frontend Lead"
estimate: "8h"
context_budget: "L"   # justified: the tightly coupled shared list/status and desktop interaction surface must render the declared states together
status: "done"
step: "COMMIT"
---

# T17 — Render desktop edge icons, five-player panels and requested status

## Place in the sequence

- **Blocked by:** T16 — Implement one shared viewer polling and freshness controller.
- **Blocks:** T18 — Render mobile selectors and one expanded five-player list, T20 — Verify end-to-end desktop/mobile journeys and document hosted evidence.
- **Wave:** 4 (dependency depth, shared-file lanes serialize overlapping changes).
- **Lane:** `extension/src/viewer/main.tsx` with T14.

## Why (user story)

> **As a** Viewer
>
> **I want** to inspect either team by hovering its desktop icon or selecting the team in the mobile extension, and recognize the linked FACEIT profile during gameplay
>
> **So that** I know who is playing in the match I am watching.
— `spec.md §4, US-02, verbatim` · full text: [spec.md](../spec.md)

> **As a** Viewer
>
> **I want** to reveal and dismiss a team independently using desktop hover or mobile tap interaction
>
> **So that** I can choose how much of the video is visible to me.
— `spec.md §4, US-04, verbatim` · full text: [spec.md](../spec.md)

> **As a** Viewer
>
> **I want** the roster overlay to reflect match completion or cancellation
>
> **So that** I do not mistake players from a previous match for live participants.
— `spec.md §4, US-05, verbatim` · full text: [spec.md](../spec.md)

> **As a** Viewer
>
> **I want** the overlay to present confirmed match data associated with the Twitch channel I am watching
>
> **So that** other channels, incomplete rosters and untrusted notifications cannot mislead me.
— `spec.md §4, US-07, verbatim` · full text: [spec.md](../spec.md)

Deliver SCR-01/02/03 with shared ordered list and status components, exposing only eligible five-player nicknames with independent pointer/keyboard behavior.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> src/viewer/                         Shared authorized roster controller plus desktop and mobile presentation
> src/shared/                        Promote compatible authorization and HTTP/origin utilities; existing UI primitives/tokens
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Team panel interaction latency | p95 ≤ 500 ms from desktop hover or mobile team tap until the selected team is visible, and from desktop pointer exit or mobile dismissal until it is closed | Measure hover, tap, pointer-exit and dismissal latency in the local viewer interaction exercise with known eligible roster state. |
> | Temporary-failure freshness | ≤ 60 s from the first unsuccessful verification of a previously confirmed current roster during one continuous interruption | Inject successive failed verification attempts and verify that desktop and mobile roster controls and any open lists disappear by the original deadline unless an eligible confirmation arrives. Check earlier invalidation by a terminal outcome, channel-link change, superseding match or contradictory roster. |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> V1-->>U1: Show left and right icons with both panels closed
> V1-->>U1: Reveal first source team from left edge
> V1-->>U1: Reveal second source team from right edge
> V1-->>U1: Keep panel open
> V1-->>U1: Close panel and retain both icons
— `sad.md §6, US-02/04 — Inspect and dismiss desktop team panels, abridged` · full text: [sad.md](../sad.md)

> alt Desktop native extension-menu highlight begins
> V-->>U: Show compact temporary-unavailability status
> V-->>U: Hide compact status
— `sad.md §6, US-07 — Bound temporary unavailability and recover known matches, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Option 1, confirmed by the project owner. Declare `backend-service` and `web-frontend` as the two owned deployable surfaces. The web frontend is a Vite-built SPA package with existing `config.html`, desktop `viewer.html` and new `mobile.html` paths. Twitch hosts both viewer entries; its native mobile application is an external host. Keep the selected-team state in React per mounted viewer, with no global state store or client-side routing needed for this feature. Use explicit entry/platform consistency checks rather than user-agent guesswork.
— `adr/0001-share-react-viewer-core-across-twitch-surfaces.md §Decision outcome, ADR 0001, abridged` · full text: [0001-share-react-viewer-core-across-twitch-surfaces.md](../adr/0001-share-react-viewer-core-across-twitch-surfaces.md)

> Return the current match identity and eligibility/failure state including the remaining grace interval when applicable. The server enforces expiry at read time; the client schedules local hiding using the remaining grace interval conservatively measured from request start so it cannot exceed the server deadline. A valid newer response can restore visibility. When channel context becomes invalid or a roster read itself fails, clear displayed data and surface an appropriate hidden/unavailable state until a successful authorized read. This distinct failure path does not extend the FACEIT grace period. Verify a hung-read case with an unresolved transport promise from a previously healthy snapshot and ensure deadline expiry clears and later successful authorized reads restore the correct state. Reset the selected team when the match or linked player changes, becomes ineligible or the host is reopened.
— `adr/0002-poll-channel-roster-state-every-three-seconds.md §Decision outcome, ADR 0002, abridged` · full text: [0002-poll-channel-roster-state-every-three-seconds.md](../adr/0002-poll-channel-roster-state-every-three-seconds.md)

> | Twitch hosted desktop/menu highlight and mobile integration | High | Official documentation establishes the platform primitives; verify actual native desktop visibility/menu interaction, authorized read context and mobile hosting/selection/closure on supported Twitch clients before feature acceptance. | Tech Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

> | default | GET 200 available and authorized. Show source team 1 left and team 2 right, both panels closed (AC-01/03/04/13). | NEW: DesktopRosterOverlay, NEW: TeamEdgeTrigger | WF-01-A |
> | default.grace | GET 200 temporarily_unavailable with eligible roster and positive grace. Retain both icons and still-valid selection. Offer status only through native highlight (AC-12b). | DesktopRosterOverlay, TeamEdgeTrigger, NEW: RosterStatus, StatusNotice | WF-01-A / WF-06-A |
> | loading.authorization | Wait for current signed Twitch context on initial entry, auth change or restored visibility. No protected content (US-03/07). | DesktopRosterOverlay | WF-01-B |
> | empty.no_match | GET 200 no_match. Clear all roster controls after terminal confirmation or ordinary observation exhaustion (AC-01b/06/07/12). | DesktopRosterOverlay | WF-01-B |
> | empty.preparing | GET 200 preparing. No icons, no temporary status even if a pregame roster is known (AC-01b/02). | DesktopRosterOverlay | WF-01-B |
> | empty.invalid_roster | GET 200 invalid_roster or trustworthy contradiction. Hide exact affected roster and any open list. No partial data (AC-11). | DesktopRosterOverlay | WF-01-B |
> | error.read | 500 storage_read_failed, 503 authorization_unavailable, transport/parse/invalid snapshot or three-second deadline expiry. Hide prior roster, apply safe retry and status (ADR 0002, US-07). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-01-B / WF-06-C |
> | hidden | Twitch hides overlay or viewer leaves. Stop polling, clear selection/status and release hit regions (AC-05, ADR 0002). | DesktopRosterOverlay | WF-01-B |
> | success.replaced | Authorized response confirms newer match or different linked player with eligible roster. Replace choices and start both lists closed (AC-07b/08). | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A |
— `screens.md §Screens, SCR-01 states: empty.no_match, default, default.grace, loading.authorization, empty.preparing, empty.invalid_roster, error.read, hidden, success.replaced, abridged` · full text: [screens.md](../screens.md)

> | default | Eligible roster and fresh hover on left icon (or deliberate keyboard activation). Reveal first team from left with about one-fifth video width (AC-03b/05). | DesktopRosterOverlay, TeamEdgeTrigger, NEW: TeamRosterList | WF-02-A |
> | default.hover_panel | Pointer moves from left icon into its contiguous panel. Keep it open and interactive (AC-05). | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList | WF-02-A |
> | empty.closed | Pointer leaves both icon and panel, keyboard leaves/dismisses, or opposite edge interacted with. Close left list, keep icons when otherwise eligible (AC-05). | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A / WF-03-A |
> | empty.invalidated | Link change, terminal, newer match, invalid roster or hidden host. Close and remove old names immediately. Show new choices closed if eligible (AC-06/07b/08/11). | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A / WF-01-B |
> | default.grace | Same selected eligible match under positive original grace, preserve open left list while hover/focus remains valid (AC-12b). | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, RosterStatus | WF-02-A / WF-06-A |
— `screens.md §Screens, SCR-02 states: default, default.hover_panel, empty.closed, empty.invalidated, default.grace, abridged` · full text: [screens.md](../screens.md)

> | default | Eligible roster and fresh hover on right icon (or deliberate keyboard activation). Reveal second team from right with about one-fifth video width (AC-03b/05). | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList | WF-03-A |
> | default.hover_panel | Move from icon into its contiguous panel. Keep second-team list open while pointer stays in either (AC-05). | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList | WF-03-A |
> | empty.closed | Leave both regions, keyboard leaves/dismisses or activate other edge. Close second-team panel, keep eligible icons (AC-05). | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A / WF-02-A |
> | empty.invalidated | Terminal, link change, newer match, invalid roster or host hide. Remove old names and choices, new eligible identities start closed (AC-06/07b/08/11). | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A / WF-01-B |
> | default.grace | Same eligible identity and positive remaining original grace. Preserve open right list while region remains valid (AC-12b). | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, RosterStatus | WF-03-A / WF-06-A |
— `screens.md §Screens, SCR-03 states: default, default.hover_panel, empty.closed, empty.invalidated, default.grace, abridged` · full text: [screens.md](../screens.md)

> | error.provider_grace.desktop | Native highlight begins while GET 200 temporarily_unavailable includes eligible complete roster and positive grace. Show concise temporary status and leave eligible choices active. Existing list state remains local (AC-12/12b). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-06-A |
> | error.provider_no_roster.desktop | Native highlight active, 200 temporarily_unavailable with no roster or original grace expired. Show compact status without icons or list (AC-01b/12/12b). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-06-B |
> | error.read.desktop | Current native highlight active with lost authorized read, invalid response, 500/503, client deadline or 429. Show safe EBS roster status / retry guidance, no roster (ADR 0002/0007). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-06-C |
> | hidden.desktop | Temporary failure present but native highlight inactive or ended. Hide notice immediately, retain actually eligible roster choices during grace if applicable (AC-12/12b). | DesktopRosterOverlay, RosterStatus | WF-01-A / WF-01-B |
— `screens.md §Screens, SCR-06 states: error.provider_grace.desktop, error.provider_no_roster.desktop, error.read.desktop, hidden.desktop, abridged` · full text: [screens.md](../screens.md)

> | default | Current context denied or invalid. Hide all choices and old names. Desktop shows no notice outside native highlight. Mobile opened shows safe denial (AC-09). | DesktopRosterOverlay, MobileRosterView, RosterStatus, StatusNotice | WF-08-A / WF-08-B / WF-08-C |
> | error.forbidden | 403 matches.access_denied (role or signed-channel mismatch). Close any roster presentation and show “Roster access denied for this channel.” without revealing reasons involving another channel (AC-09). | DesktopRosterOverlay, MobileRosterView, RosterStatus, StatusNotice | WF-08-B / WF-08-C |
> | error.invalid_context | 401 matches.invalid_token or missing/expired/invalid current Twitch context. Cancel old read generation, show “Twitch authorization unavailable.” when permitted and wait for fresh context or reopen. | DesktopRosterOverlay, MobileRosterView, RosterStatus, StatusNotice | WF-08-B / WF-08-C |
— `screens.md §Screens, SCR-08 states: default, error.forbidden, error.invalid_context, abridged` · full text: [screens.md](../screens.md)

> - **Theme.** Reuse `--surface` (#18181b), `--text` (#f4f4f5), `--space`, `--font-family`, `--heading-size`, `--border` (#464649), `--accent` (#bf94ff), `--control-surface` (#303033), `--notice-surface` (#252529) and `--error-text` (#ffb4ab) from existing tokens. Icons use neutral dark controls and distinct source-team labels. Panels/lists use readable opaque dark surfaces. Linked player uses accent, bold weight and the visible text “Linked player” (not color alone). Render FACEIT strings only as text. Team name fallback is “Team 1” or “Team 2” when null. Source team labels do not change when in-game sides switch.
— `screens.md §Shared viewer layout and interaction rules, shared constraints, abridged` · full text: [screens.md](../screens.md)

**Fallback:** If an inlined slice is insufficient, ambiguous or contradicts the current code, read the full named artifact. The upstream text and verified repository behavior are authoritative. Do not invent missing requirements.

## Data delta

No DB changes.

## API contract

- `GET /api/v1/channels/{channel_id}/match-roster` (`getChannelRoster`). Path channel_id must equal the signed channel. JWT bearer, viewer/moderator/broadcaster in own channel. Read-only, no-store.
- `available`: roster present, grace_remaining_ms null. `temporarily_unavailable` with eligible roster: grace_remaining_ms 1–60000 integer; hidden states unconfigured, no_match, preparing, invalid_roster, temporarily_unavailable: roster null and grace null.
- Roster fields: faceit_match_id, linked_faceit_player_id, teams. Teams exactly 2 ordered positions [1, 2]; team fields team_position, team_name, players. Each has exactly 5 players, fields faceit_player_id, nickname, all ten IDs distinct and exactly one matches linked_faceit_player_id. team_name nullable.
- Responses: `200` ChannelRosterState (Cache-Control), `401` `matches.invalid_token` (Cache-Control, WWW-Authenticate), `403` `matches.access_denied` (Cache-Control), `429` `matches.roster_rate_limited` (Cache-Control, Retry-After), `500` `matches.storage_read_failed` (Cache-Control), `503` `matches.authorization_unavailable` (Cache-Control).
— `contracts/openapi.yaml §paths/components, operationId getChannelRoster, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

## Acceptance criteria

[Viewer.acceptance.test.tsx](../../../../extension/src/viewer/Viewer.acceptance.test.tsx) covers automatic discovery on both surfaces, quiet preparation, exhausted verification and late events after replacement. See the lifecycle test and the incomplete exhaustion and reconciliation test (AC-01, AC-01b, AC-02, AC-07).

### AC-01 — happy

> **Given** a Broadcaster's Twitch channel links a pre-enrolled test player and the linked player starts a regular FACEIT CS2 match whose lifecycle notifications are delivered
>
> **When** the match is confirmed to be in gameplay with a complete match roster containing the linked FACEIT Player ID
>
> **Then** the channel's current match becomes available automatically through two desktop team icons and two team selectors in the opened mobile extension, without any match entry or additional broadcaster action.
— `spec.md §5, AC-01, verbatim` · full text: [spec.md](../spec.md)

### AC-01b — error

> **Given** a match lifecycle notification has identified a candidate match, but FACEIT still reports preparations, its verification is temporarily unavailable, or its details are incomplete
>
> **When** a subsequent verification can be attempted within the defined retry budget
>
> **Then** the extension automatically rechecks the known match until FACEIT confirms gameplay and complete eligible details, a terminal outcome is confirmed, or the defined observation window or failure retry budget is exhausted. A successful confirmation that the match is still preparing is an ordinary pre-game state, with no temporary-unavailability status. Once the match becomes eligible, the corresponding desktop team icons or mobile team selectors are available. If required information remains unavailable or incomplete after the failure retry budget is exhausted, the unconfirmed roster remains hidden and temporary unavailability is reported; a later relevant notification may trigger another verification attempt. This does not require discovery of a match whose notifications were never received.
— `spec.md §5, AC-01b, verbatim` · full text: [spec.md](../spec.md)

### AC-02 — domain invariant

> **Given** the extension has identified a linked player's match and FACEIT reports that the match is still preparing for gameplay
>
> **When** its match roster becomes available before game start
>
> **Then** desktop team icons and panels remain hidden and the mobile extension offers no team selections or player lists until FACEIT confirms gameplay and the complete eligible roster. Creation or readiness alone does not establish gameplay. The discovered match is rechecked as described in AC-01b during its pre-game observation window. If a subsequent trustworthy current evaluation of a previously confirmed match affirmatively reports ordinary preparation instead of ongoing gameplay, that roster loses eligibility immediately and both surfaces close its lists. Restore only after a fresh eligible ongoing confirmation for the still-latest, nonterminal match. An unsuccessful or inconclusive retrieval follows the temporary-failure behavior in AC-12b.
— `spec.md §5, AC-02, verbatim` · full text: [spec.md](../spec.md)

### AC-03 — happy

> **Given** a match roster has been confirmed for the channel's current match
>
> **When** a Viewer watches the channel on the desktop overlay without hovering over either team icon
>
> **Then** the Viewer sees one team icon on the left edge and one on the right edge of the video. Both team panels are closed, and the remainder of the video is unobstructed by the roster.
— `spec.md §5, AC-03, verbatim` · full text: [spec.md](../spec.md)

### AC-03b — happy

> **Given** both team icons are available on the desktop overlay for the current match
>
> **When** the Viewer hovers over either team icon
>
> **Then** its team panel opens from the matching edge and occupies approximately one fifth of the video width. The panel identifies that team and displays its five FACEIT nicknames. The left team follows the first team in the FACEIT source order and the right team follows the second team, with the linked player's nickname highlighted wherever it occurs. These assignments remain consistent when gameplay sides change.
— `spec.md §5, AC-03b, verbatim` · full text: [spec.md](../spec.md)

### AC-05 — happy

> **Given** two Viewers are watching the same channel during a current match and the interacting Viewer uses the desktop overlay
>
> **When** one Viewer hovers over either team icon, moves the pointer into the opened team panel, and then moves it outside the icon and panel
>
> **Then** that Viewer's team panel opens from the corresponding edge, stays open while the pointer is over the icon or panel, and closes when the pointer leaves both. The other Viewer's panel state is unaffected and both viewers are associated with the same current match.
— `spec.md §5, AC-05, verbatim` · full text: [spec.md](../spec.md)

### AC-06 — happy

> **Given** the current match's desktop team icons or mobile team selectors are available, with a team list open or closed
>
> **When** FACEIT confirms a terminal outcome for that match, including through an authenticated, valid terminal notification identifying that match
>
> **Then** the extension clears the match, hides both desktop team icons, removes the mobile team selectors, and closes any open team panel or mobile player list for existing and newly joining viewers. A valid authenticated terminal notification for that match is sufficient for clearing it even if a subsequent details retrieval fails. Viewers no longer see nicknames from the ended match.
— `spec.md §5, AC-06, verbatim` · full text: [spec.md](../spec.md)

### AC-07 — domain invariant

> **Given** a linked profile has a confirmed terminal outcome for a previous match or a distinct confirmed current match
>
> **When** a duplicate or late match lifecycle notification for the previous match arrives
>
> **Then** the extension keeps the previous match cleared and preserves any distinct confirmed current match. An ended or superseded match cannot become current again because of an older notification.
— `spec.md §5, AC-07, verbatim` · full text: [spec.md](../spec.md)

### AC-11 — domain invariant

> **Given** a discovered match has missing nicknames, duplicate player identities, incorrect team sizes, or does not contain the linked FACEIT Player ID
>
> **When** the match details are evaluated for display in the channel
>
> **Then** no desktop team icons or panels and no mobile team selectors or player lists for that match are available in that channel until the two teams and membership are confirmed. A newer trustworthy successful response that contradicts the previously confirmed roster by reporting invalid team sizes, duplicate or missing player identities, missing or empty nicknames, or absence of the linked player invalidates that roster for the affected channel immediately. This authoritative contradiction is distinct from an unsuccessful or untrusted retrieval in AC-12b. Hide its desktop and mobile roster controls and lists until eligible details are confirmed again. Viewers see no fabricated or partial player list.
— `spec.md §5, AC-11, verbatim` · full text: [spec.md](../spec.md)

### AC-12 — error

> **Given** the channel is unconfigured, a match has not been confirmed, or required match information cannot currently be obtained
>
> **When** a Viewer accesses the roster overlay
>
> **Then** the desktop team icons and panels are hidden if there is no eligible confirmed roster, leaving the video unobstructed. The desktop compact failure status is revealed when the Viewer highlights the extension in the Twitch player menu and disappears when the native highlight ends. In the opened mobile extension, team selectors and player lists are unavailable if there is no eligible roster, and the normal no-match state is distinguishable from temporary retrieval failure. Closing the mobile extension leaves the stream unobstructed. A confirmed terminal outcome or link change always removes the now-ineligible roster.
— `spec.md §5, AC-12, verbatim` · full text: [spec.md](../spec.md)

### AC-12b — error

> **Given** a current roster has already been confirmed and its channel association is still valid
>
> **When** a verification attempt cannot confirm the existing match because FACEIT is temporarily unavailable
>
> **Then** the last confirmed roster remains available for at most 60 seconds from the first unsuccessful attempt in the current interruption, with temporary unavailability indicated in the extension status. Repeated unsuccessful attempts do not extend this interval. If FACEIT confirms the current eligible roster again within the interval, regular display resumes. Otherwise all desktop team icons and open panels and mobile team selectors and open lists disappear at the deadline and become available again only after eligible current match data has been confirmed. A confirmed terminal notification, link change, superseding match or contradictory newer roster invalidates the previous roster without waiting for the deadline.
— `spec.md §5, AC-12b, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Compose transparent viewer root, shared TeamRosterList with text-only exact order and visible linked-player cue, TeamEdgeTrigger semantic button and DesktopRosterOverlay CSS Modules. Reuse existing tokens and share StatusNotice without changing configuration rendering. This roster-only increment uses about 20% width and names only. Historical stats visual is future step 5.
- [ ] Anchor one compact icon at each video edge, both panels closed on entry. Hover or deliberate keyboard activation opens corresponding panel, contiguous icon/panel keeps it open, leaving both closes. Opposite icon remains visible, fresh interaction required on new match even under stationary pointer. Ensure noninteractive clear surface and accessible focus/dismissal.
- [ ] Implement RosterStatus using safe state copy/placement and native desktop-highlight gating for provider grace, unavailable, read failure/rate limit and denied context. No status or icons for normal empty, preparing, invalid roster or hidden context. Use existing controller eligibility/generation resets.
- [ ] Mount actual desktop root at viewer entry and test ordered two-team display, exact five text rows/highlight, independent instances, hover → panel → exit, accessible focus, terminal/link change/supersession/expiry clear, no hidden desktop status outside native highlight.

## Edge cases

| Case | Behaviour |
|---|---|
| Hover enters panel from matching icon | Remain open while pointer is in either contiguous region. |
| New roster appears under stationary old pointer | Reset both panels; require fresh hover or deliberate keyboard activation. |
| Provider grace with native highlight | Status appears only while host highlight, eligible roster remains until original expiry. |
| Ineligible/denied/hidden context | No team controls or old names; safe status only if permitted. |

## Definition of Done

- [ ] Desktop component tests pass SCR-01/02/03/06/08 states, order/highlight, contiguous hover/exit, independent viewers and host-gated status. Existing config UI remains compatible.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
