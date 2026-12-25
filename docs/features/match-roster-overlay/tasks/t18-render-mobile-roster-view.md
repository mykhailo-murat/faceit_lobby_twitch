---
id: "T18"
title: "Render mobile selectors and one expanded five-player list"
layer: "ui"
deps: ["T16", "T17"]
blocks: ["T20", "T40"]
acs: ["AC-01", "AC-01b", "AC-02", "AC-03c", "AC-04", "AC-05b", "AC-07", "AC-08", "AC-12", "AC-12b", "AC-13"]
files_hint: ["extension/src/viewer/MobileRosterView.tsx", "extension/src/viewer/MobileRosterView.module.css", "extension/src/viewer/mobile.tsx", "extension/src/shared/ui/ExtensionView.tsx", "extension/src/shared/ui/ExtensionView.module.css", "extension/src/viewer/MobileRosterView.test.tsx", "extension/src/shared/ui/ExtensionView.test.tsx"]
owner: "Frontend Lead"
estimate: "6h"
context_budget: "L"   # justified: the single mobile surface composes the shared controls and preserves local selection across all declared states
status: "done"
step: "COMMIT"
---

# T18 — Render mobile selectors and one expanded five-player list

## Place in the sequence

- **Blocked by:** T16 — Implement one shared viewer polling and freshness controller, T17 — Render desktop edge icons, five-player panels and requested status.
- **Blocks:** T20 — Verify end-to-end desktop/mobile journeys and document hosted evidence.
- **Wave:** 5 (dependency depth, shared-file lanes serialize overlapping changes).
- **Lane:** `extension/src/viewer/mobile.tsx` with T14.

## Why (user story)

> **As a** Viewer
>
> **I want** to inspect either team by hovering its desktop icon or selecting the team in the mobile extension, and recognize the linked FACEIT profile during gameplay
>
> **So that** I know who is playing in the match I am watching.
— `spec.md §4, US-02, verbatim` · full text: [spec.md](../spec.md)

> **As a** Viewer
>
> **I want** to open the stream during an already discovered current match and immediately have both team selections available on my viewer surface
>
> **So that** I can identify players even if I missed the match start.
— `spec.md §4, US-03, verbatim` · full text: [spec.md](../spec.md)

> **As a** Viewer
>
> **I want** to reveal and dismiss a team independently using desktop hover or mobile tap interaction
>
> **So that** I can choose how much of the video is visible to me.
— `spec.md §4, US-04, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
>
> **I want** replacing or removing the channel link to prevent the old profile's matches from appearing in my channel
>
> **So that** the roster always follows my saved profile selection.
— `spec.md §4, US-06, verbatim` · full text: [spec.md](../spec.md)

> **As a** Viewer
>
> **I want** the overlay to present confirmed match data associated with the Twitch channel I am watching
>
> **So that** other channels, incomplete rosters and untrusted notifications cannot mislead me.
— `spec.md §4, US-07, verbatim` · full text: [spec.md](../spec.md)

Deliver SCR-04/05 with touch-specific independent local team interaction and a compact mobile-host status using the same authorized roster/controller.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> viewer.html / mobile.html           Existing desktop entry gains Helper; mobile entry packaged with explicit mode
> src/viewer/                         Shared authorized roster controller plus desktop and mobile presentation
> src/shared/                        Promote compatible authorization and HTTP/origin utilities; existing UI primitives/tokens
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Team panel interaction latency | p95 ≤ 500 ms from desktop hover or mobile team tap until the selected team is visible, and from desktop pointer exit or mobile dismissal until it is closed | Measure hover, tap, pointer-exit and dismissal latency in the local viewer interaction exercise with known eligible roster state. |
> | Concurrent viewers | ≥ 10 local viewer sessions across at least two channels, including both desktop and mobile viewer contexts and two viewers of one channel | Exercise concurrent reads and independent desktop hover, pointer exit, and mobile selection and dismissal interactions |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> V1-->>U1: Show two source-ordered team selectors with lists closed
> U1->>V1: Tap either team selector
> alt Tap other team
> else Retap selected team or dismiss list
> U1->>V1: Close extension
> U1->>V1: Reopen extension
— `sad.md §6, US-02/04 — Select and dismiss mobile player lists, abridged` · full text: [sad.md](../sad.md)

> else Opened mobile extension
> V-->>U: Show temporary state in mobile extension
— `sad.md §6, US-07 — Bound temporary unavailability and recover known matches, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Option 1, confirmed by the project owner. Declare `backend-service` and `web-frontend` as the two owned deployable surfaces. The web frontend is a Vite-built SPA package with existing `config.html`, desktop `viewer.html` and new `mobile.html` paths. Twitch hosts both viewer entries; its native mobile application is an external host. Keep the selected-team state in React per mounted viewer, with no global state store or client-side routing needed for this feature. Use explicit entry/platform consistency checks rather than user-agent guesswork.
— `adr/0001-share-react-viewer-core-across-twitch-surfaces.md §Decision outcome, ADR 0001, abridged` · full text: [0001-share-react-viewer-core-across-twitch-surfaces.md](../adr/0001-share-react-viewer-core-across-twitch-surfaces.md)

> **Chosen:** Option 1, confirmed by the project owner. An authorized visible viewer reads immediately on entry, after an auth-context change and after visibility restoration, then at three-second intervals. Allow at most one in-flight poll per mounted viewer, with an owner-approved three-second end-to-end client deadline covering network and response decoding; abort on expiry and ignore late completion. A timeout clears the displayed roster just as an unsuccessful EBS read does, even when the prior roster was healthy. Resume polling or retry after the applicable backoff until a successful authorized snapshot is received. Polls read the canonical committed snapshot only, without contacting FACEIT. Suspend polling when the host hides the viewer or the mobile view unmounts, and reconcile on reopen. Apply fresh token and context generation to each request; abort/ignore obsolete responses. Do not cache protected results in browser or intermediaries.
— `adr/0002-poll-channel-roster-state-every-three-seconds.md §Decision outcome, ADR 0002, abridged` · full text: [0002-poll-channel-roster-state-every-three-seconds.md](../adr/0002-poll-channel-roster-state-every-three-seconds.md)

> | Twitch hosted desktop/menu highlight and mobile integration | High | Official documentation establishes the platform primitives; verify actual native desktop visibility/menu interaction, authorized read context and mobile hosting/selection/closure on supported Twitch clients before feature acceptance. | Tech Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

> | default | GET 200 available. Display two team selectors in source order, with neither list expanded (AC-01/03c/04/13). | NEW: MobileRosterView, ExtensionView, Native button | WF-04-A |
> | default.grace | Temporarily unavailable but previous roster remains eligible with positive grace. Retain selectors or current selected list. Show temporary status inline (AC-12b). | MobileRosterView, ExtensionView, Native button, RosterStatus, StatusNotice | WF-04-A / WF-05-A / WF-06-D |
> | loading.snapshot | Authorized first/reopen read pending. Show “Loading roster…” without selectors until eligible read (AC-04). | MobileRosterView, ExtensionView, StatusNotice | WF-04-B |
> | empty.no_match | GET 200 no_match, including confirmed terminal clear or no eligible current selection. Show “No current match.” (AC-06/07/12). | MobileRosterView, ExtensionView, StatusNotice | WF-04-C |
> | empty.unconfigured | GET 200 unconfigured. Show “No FACEIT profile linked.” No selectors or list (AC-08/12). | MobileRosterView, ExtensionView, StatusNotice | WF-04-C |
> | empty.preparing | GET 200 preparing. Show “Waiting for gameplay.” This is an ordinary state, with no temporary failure treatment (AC-01b/02). | MobileRosterView, ExtensionView, StatusNotice | WF-04-C |
> | empty.invalid_roster | GET 200 invalid_roster. Show “No eligible roster.” No partial player data (AC-11). | MobileRosterView, ExtensionView, StatusNotice | WF-04-C |
> | error.read | 500 storage_read_failed, 503 authorization_unavailable or transport/invalid response/three-second deadline. Clear roster and show temporary roster read failure (ADR 0002, US-07). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-F |
> | hidden | Mobile extension closed or host hides/unmounts view. Stop polling, clear selection, no extension content overlays stream (AC-05b/12). | MobileRosterView | WF-04-D |
> | success.recovered | Authorized eligible recovery from hidden/invalid state starts closed. Same still-valid identity during grace can preserve selected list (AC-12b). | MobileRosterView, ExtensionView, Native button | WF-04-A / WF-05-A |
— `screens.md §Screens, SCR-04 states: default, default.grace, loading.snapshot, empty.no_match, empty.unconfigured, empty.preparing, empty.invalid_roster, error.read, hidden, success.recovered, abridged` · full text: [screens.md](../screens.md)

> | default | Tap team 1 while complete eligible roster visible. First selector active and expanded, reveal five first-team nicknames in source order (AC-03c). | MobileRosterView, ExtensionView, Native button, TeamRosterList | WF-05-A |
> | default.second | Tap team 2 while eligible. Second selector active and expanded, reveal its five names and linked player where present (AC-03c). | MobileRosterView, ExtensionView, Native button, TeamRosterList | WF-05-B |
> | success.switched | Tap the other selector. Replace list atomically in local view, never show both expanded (AC-03c/05b). | MobileRosterView, ExtensionView, Native button, TeamRosterList | WF-05-A / WF-05-B |
> | empty.dismissed | Retap selected team or choose Close team list. Collapse the list only, leave both current selectors available (AC-05b). | MobileRosterView, ExtensionView, Native button | WF-04-A |
> | empty.invalidated | Terminal outcome, newer latest match, effective link change, contradictory membership or invalid roster. Clear old list immediately. New eligible choices start closed or show ordinary hidden state (AC-06/07/07b/08/11). | MobileRosterView, ExtensionView, StatusNotice | WF-04-A / WF-04-C |
> | default.grace | Selected eligible roster remains within fixed grace. Keep current list and show temporarily unavailable status inline (AC-12b). | MobileRosterView, ExtensionView, Native button, TeamRosterList, RosterStatus, StatusNotice | WF-05-A / WF-05-B / WF-06-D |
> | hidden | User closes extension or host hides view. Clear selection, stop polling and return to host (AC-05b). | MobileRosterView | WF-04-D |
— `screens.md §Screens, SCR-05 states: default, default.second, success.switched, empty.dismissed, empty.invalidated, default.grace, hidden, abridged` · full text: [screens.md](../screens.md)

> | error.provider_grace.mobile | Open mobile view during eligible positive grace. Show inline provider status above selectors and any still-active list (AC-12b). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-D |
> | error.provider_no_roster.mobile | Open mobile with unavailable state and null roster or expired grace. Render status only beneath heading, with no choices/lists (AC-01b/12/12b). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-E |
> | error.read.mobile | Open mobile on EBS read failure or 429. Show distinct temporary read guidance and backoff, no roster (ADR 0002/0007). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-F |
> | hidden.mobile | Close mobile or host hide. Remove status and list, stop polling and restore only after authoritatively reopening. | MobileRosterView, RosterStatus | WF-04-D |
— `screens.md §Screens, SCR-06 states: error.provider_grace.mobile, error.provider_no_roster.mobile, error.read.mobile, hidden.mobile, abridged` · full text: [screens.md](../screens.md)

> | error.invalid_context | 401 matches.invalid_token or missing/expired/invalid current Twitch context. Cancel old read generation, show “Twitch authorization unavailable.” when permitted and wait for fresh context or reopen. | DesktopRosterOverlay, MobileRosterView, RosterStatus, StatusNotice | WF-08-B / WF-08-C |
> | error.forbidden | 403 matches.access_denied (role or signed-channel mismatch). Close any roster presentation and show “Roster access denied for this channel.” without revealing reasons involving another channel (AC-09). | DesktopRosterOverlay, MobileRosterView, RosterStatus, StatusNotice | WF-08-B / WF-08-C |
— `screens.md §Screens, SCR-08 states: error.invalid_context, error.forbidden, abridged` · full text: [screens.md](../screens.md)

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

### AC-03c — happy

> **Given** a confirmed current match is available and a Viewer opens the Twitch mobile extension view
>
> **When** the Viewer sees and taps one of the two team selectors
>
> **Then** the mobile view initially offers both teams in FACEIT source order with neither player list expanded. Tapping one selector reveals its five player nicknames and highlights the linked player when present. Tapping the other selector displays its team instead. The selections use the available mobile extension area and the team assignment remains consistent when gameplay sides change.
— `spec.md §5, AC-03c, verbatim` · full text: [spec.md](../spec.md)

### AC-04 — happy

> **Given** a current match and its complete match roster are already known to the extension
>
> **When** a Viewer joins the stream or reloads the extension during gameplay
>
> **Then** both desktop team icons are available with their panels initially closed, or both mobile team selectors are available with neither player list expanded when the mobile extension opens. The Viewer can reveal the corresponding current team without waiting for another match lifecycle notification or a new match.
— `spec.md §5, AC-04, verbatim` · full text: [spec.md](../spec.md)

### AC-05b — happy

> **Given** a mobile Viewer has opened the extension for a current match and a second Viewer watches the same channel on either supported surface
>
> **When** the mobile Viewer taps a team selector, taps that selector again or dismisses the team list, or switches to the other team
>
> **Then** the selected five-player list opens, closes to the two-selector view, or switches as appropriate. The selection is local to that Viewer and the second Viewer's state is unaffected. Closing and reopening the mobile extension begins again with neither team list expanded.
— `spec.md §5, AC-05b, verbatim` · full text: [spec.md](../spec.md)

### AC-07 — domain invariant

> **Given** a linked profile has a confirmed terminal outcome for a previous match or a distinct confirmed current match
>
> **When** a duplicate or late match lifecycle notification for the previous match arrives
>
> **Then** the extension keeps the previous match cleared and preserves any distinct confirmed current match. An ended or superseded match cannot become current again because of an older notification.
— `spec.md §5, AC-07, verbatim` · full text: [spec.md](../spec.md)

### AC-08 — cross-context

> **Given** a Broadcaster's channel link refers to a profile with a current match
>
> **When** the Broadcaster replaces or unlinks the saved profile
>
> **Then** viewers of that channel stop receiving the prior profile's roster and any open desktop or mobile list showing it is cleared, including after subsequent notifications for the old profile. If the new linked profile has a known current match, its desktop team icons and mobile team selectors become available with their lists closed. Other channels linked to either profile retain their own associations.
— `spec.md §5, AC-08, verbatim` · full text: [spec.md](../spec.md)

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

### AC-13 — cross-context

> **Given** a FACEIT profile is linked to multiple Twitch channels or separate profiles are linked to different channels
>
> **When** an eligible match is discovered or ends for a linked FACEIT Player ID
>
> **Then** every channel currently linked to a participant in that match receives its corresponding current match state, while channels linked to non-participants are unaffected. Every channel uses the same FACEIT team order for a given match and highlights its own linked player.
— `spec.md §5, AC-13, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Compose mobile entry and MobileRosterView using shared controller, TeamRosterList/RosterStatus, native buttons, scoped ExtensionView mobile shell and existing theme tokens. Keep host chat-area layout distinct from desktop transparent overlay. Preserve existing config shell behavior.
- [ ] Show both source-ordered selectors initially collapsed. Tap one to display only its exact five names and linked-player cue, switch to other, retap or dismiss via Close team list. Responsive wrap/stack and touch targets support narrow constraints, scrolling stays inside opened view.
- [ ] Render appropriate ordinary empty/loading status or temporary unavailable/denied state in the opened view. During positive eligible grace preserve still-valid local list. At invalidation/deadline/link/host hide clear data. Reopen starts collapsed and immediately reads current authorization. Historical stats remain roadmap step 5. Team selection is local read-only interaction.
- [ ] Test tap/dismiss/switch, selected indication, source order and highlight, independent second viewer, narrow layout state, hidden/reopen reset, ordinary and failure copy, controller identity and exact expiry.

## Edge cases

| Case | Behaviour |
|---|---|
| Retap selected or dismiss | Return to two eligible selectors with no list expanded. |
| Switch teams | Replace the single list without a second expanded panel. |
| Close/reopen host mobile | Stop old interaction and start current list closed. |
| Missing/expired/contradictory/denied state | No stale names or selectors. |

## Definition of Done

- [ ] Mobile Vitest tests cover SCR-04/05/06/08, touch selection and collapse/reset, independent views, current eligibility and shared component regression.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
