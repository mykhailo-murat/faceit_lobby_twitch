---
id: "T20"
title: "Verify end-to-end desktop/mobile journeys and document hosted evidence"
layer: "tests"
deps: ["T17", "T18", "T19"]
blocks: ["T29"]
acs: ["AC-01", "AC-04", "AC-05", "AC-05b", "AC-06", "AC-08", "AC-12b", "AC-13"]
files_hint: ["backend/tests/match_viewer_fixture.py", "extension/src/viewer/Viewer.acceptance.test.tsx", "docs/features/match-roster-overlay/verification.md", "CLAUDE.md"]
owner: "Tech Lead"
estimate: "8h"
context_budget: "L"   # justified: end-to-end acceptance must exercise both viewer surfaces and the actual EBS state transitions together
status: "done"
step: "COMMIT"
---

# T20 — Verify end-to-end desktop/mobile journeys and document hosted evidence

## Place in the sequence

- **Blocked by:** T17 — Render desktop edge icons, five-player panels and requested status, T18 — Render mobile selectors and one expanded five-player list, T19 — Verify integrated backend match lifecycle and local load targets.
- **Blocks:** T29 — Diagnose and restore concurrent channel configuration latency gate.
- **Wave:** 9 (dependency depth, shared-file lanes serialize overlapping changes).
- **Lane:** Own lane. No shared planned files with other tasks..

## Why (user story)

> **As a** Broadcaster
>
> **I want** the extension to follow the FACEIT profile linked to my Twitch channel automatically when I play a new match
>
> **So that** my viewers get the correct roster without manual match entry.
— `spec.md §4, US-01, verbatim` · full text: [spec.md](../spec.md)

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

> **As a** Viewer
>
> **I want** the roster overlay to reflect match completion or cancellation
>
> **So that** I do not mistake players from a previous match for live participants.
— `spec.md §4, US-05, verbatim` · full text: [spec.md](../spec.md)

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

Demonstrate that the real EBS drives both packaged viewer surfaces, capture local measurements and document the remaining hosted real-match acceptance evidence.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> tests/                              Existing pytest, migrate both directions, local contract/service/integration coverage
> viewer.html / mobile.html           Existing desktop entry gains Helper; mobile entry packaged with explicit mode
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Roster availability latency | p95 ≤ 10 s after both gameplay and complete roster eligibility can be confirmed through FACEIT | Timestamp provider eligibility confirmation and both desktop team icons or both team selectors in an already opened mobile view during the local integration exercise. In both real test match journeys also measure actual gameplay start to icon availability, including match discovery delay. The acceptable end-to-end detection bound remains an open question. |
> | Team panel interaction latency | p95 ≤ 500 ms from desktop hover or mobile team tap until the selected team is visible, and from desktop pointer exit or mobile dismissal until it is closed | Measure hover, tap, pointer-exit and dismissal latency in the local viewer interaction exercise with known eligible roster state. |
> | Terminal and link-change visibility | p95 ≤ 10 s after the terminal outcome or link change has been accepted | Compare accepted transitions with removal of desktop icons and mobile selectors and closure of open lists in existing viewer sessions during paced lifecycle cases |
> | Concurrent viewers | ≥ 10 local viewer sessions across at least two channels, including both desktop and mobile viewer contexts and two viewers of one channel | Exercise concurrent reads and independent desktop hover, pointer exit, and mobile selection and dismissal interactions |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> V->>S: Refresh authorized snapshot
> V-->>U: Enable both team choices with lists closed
— `sad.md §6, US-01 — Discover and verify a known match, abridged` · full text: [sad.md](../sad.md)

> U1->>V1: Tap either team selector
> U1->>V1: Close extension
> U1->>V1: Reopen extension
— `sad.md §6, US-02/04 — Select and dismiss mobile player lists, abridged` · full text: [sad.md](../sad.md)

> U1->>V1: Move pointer from icon into corresponding panel
> U1->>V1: Leave both icon and panel
— `sad.md §6, US-02/04 — Inspect and dismiss desktop team panels, abridged` · full text: [sad.md](../sad.md)

> opt Local grace or three-second authorized-read deadline expires
> V-->>U: Restore team choices with lists closed
— `sad.md §6, US-07 — Bound temporary unavailability and recover known matches, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Option 1, confirmed by the project owner. Declare `backend-service` and `web-frontend` as the two owned deployable surfaces. The web frontend is a Vite-built SPA package with existing `config.html`, desktop `viewer.html` and new `mobile.html` paths. Twitch hosts both viewer entries; its native mobile application is an external host. Keep the selected-team state in React per mounted viewer, with no global state store or client-side routing needed for this feature. Use explicit entry/platform consistency checks rather than user-agent guesswork.
— `adr/0001-share-react-viewer-core-across-twitch-surfaces.md §Decision outcome, ADR 0001, abridged` · full text: [0001-share-react-viewer-core-across-twitch-surfaces.md](../adr/0001-share-react-viewer-core-across-twitch-surfaces.md)

> Return the current match identity and eligibility/failure state including the remaining grace interval when applicable. The server enforces expiry at read time; the client schedules local hiding using the remaining grace interval conservatively measured from request start so it cannot exceed the server deadline. A valid newer response can restore visibility. When channel context becomes invalid or a roster read itself fails, clear displayed data and surface an appropriate hidden/unavailable state until a successful authorized read. This distinct failure path does not extend the FACEIT grace period. Verify a hung-read case with an unresolved transport promise from a previously healthy snapshot and ensure deadline expiry clears and later successful authorized reads restore the correct state. Reset the selected team when the match or linked player changes, becomes ineligible or the host is reopened.
— `adr/0002-poll-channel-roster-state-every-three-seconds.md §Decision outcome, ADR 0002, abridged` · full text: [0002-poll-channel-roster-state-every-three-seconds.md](../adr/0002-poll-channel-roster-state-every-three-seconds.md)

> | Twitch hosted desktop/menu highlight and mobile integration | High | Official documentation establishes the platform primitives; verify actual native desktop visibility/menu interaction, authorized read context and mobile hosting/selection/closure on supported Twitch clients before feature acceptance. | Tech Lead |
> | Live FACEIT gameplay detection lag and observation-window exhaustion | High | Use authenticated discovery plus ongoing detail verification; measure actual start-to-visible targets using pre-enrolled real matches, tune observation/cadence within provider budget when evidence warrants. Unknown missed-notification recovery remains roadmap step 6. | Tech Lead |
> | End-to-end gameplay-start-to-first-available bound | Open question | Retain spec §8 question. Measure both real test-match workflows and agree the bound before feature acceptance; the spec's eligibility-based target remains applicable. | Tech Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

> | default | GET 200 available and authorized. Show source team 1 left and team 2 right, both panels closed (AC-01/03/04/13). | NEW: DesktopRosterOverlay, NEW: TeamEdgeTrigger | WF-01-A |
> | hidden | Twitch hides overlay or viewer leaves. Stop polling, clear selection/status and release hit regions (AC-05, ADR 0002). | DesktopRosterOverlay | WF-01-B |
> | error.read | 500 storage_read_failed, 503 authorization_unavailable, transport/parse/invalid snapshot or three-second deadline expiry. Hide prior roster, apply safe retry and status (ADR 0002, US-07). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-01-B / WF-06-C |
> | error.grace_expired | Local or server original grace reaches zero, or read loses eligibility. Clear choices and lists immediately without waiting for next poll (AC-12b). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-01-B / WF-06-B |
— `screens.md §Screens, SCR-01 states: default, hidden, error.read, error.grace_expired, abridged` · full text: [screens.md](../screens.md)

> | default.hover_panel | Pointer moves from left icon into its contiguous panel. Keep it open and interactive (AC-05). | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList | WF-02-A |
> | empty.closed | Pointer leaves both icon and panel, keyboard leaves/dismisses, or opposite edge interacted with. Close left list, keep icons when otherwise eligible (AC-05). | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A / WF-03-A |
— `screens.md §Screens, SCR-02 states: default.hover_panel, empty.closed, abridged` · full text: [screens.md](../screens.md)

> | default | Eligible roster and fresh hover on right icon (or deliberate keyboard activation). Reveal second team from right with about one-fifth video width (AC-03b/05). | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList | WF-03-A |
> | empty.closed | Leave both regions, keyboard leaves/dismisses or activate other edge. Close second-team panel, keep eligible icons (AC-05). | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A / WF-02-A |
— `screens.md §Screens, SCR-03 states: default, empty.closed, abridged` · full text: [screens.md](../screens.md)

> | default | GET 200 available. Display two team selectors in source order, with neither list expanded (AC-01/03c/04/13). | NEW: MobileRosterView, ExtensionView, Native button | WF-04-A |
> | hidden | Mobile extension closed or host hides/unmounts view. Stop polling, clear selection, no extension content overlays stream (AC-05b/12). | MobileRosterView | WF-04-D |
— `screens.md §Screens, SCR-04 states: default, hidden, abridged` · full text: [screens.md](../screens.md)

> | success.switched | Tap the other selector. Replace list atomically in local view, never show both expanded (AC-03c/05b). | MobileRosterView, ExtensionView, Native button, TeamRosterList | WF-05-A / WF-05-B |
> | empty.dismissed | Retap selected team or choose Close team list. Collapse the list only, leave both current selectors available (AC-05b). | MobileRosterView, ExtensionView, Native button | WF-04-A |
— `screens.md §Screens, SCR-05 states: success.switched, empty.dismissed, abridged` · full text: [screens.md](../screens.md)

> | error.provider_grace.desktop | Native highlight begins while GET 200 temporarily_unavailable includes eligible complete roster and positive grace. Show concise temporary status and leave eligible choices active. Existing list state remains local (AC-12/12b). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-06-A |
> | error.provider_no_roster.mobile | Open mobile with unavailable state and null roster or expired grace. Render status only beneath heading, with no choices/lists (AC-12/12b). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-E |
— `screens.md §Screens, SCR-06 states: error.provider_grace.desktop, error.provider_no_roster.mobile, abridged` · full text: [screens.md](../screens.md)

> | success.saved | Confirmed PUT 200 after new or replacement/same-player confirmation. Show actual committed profile and Profile saved. Viewer follows effective saved link on next authorized snapshot. | ExtensionView, ChannelConfiguration, ProfileSummary, StatusNotice | WF-07-A |
> | success.unlinked | DELETE 200 link null or confirmed absence. Show Profile unlinked and unconfigured search. Viewer removes old roster on next successful current read (AC-08). | ExtensionView, ChannelConfiguration, ProfileSearchForm, StatusNotice | WF-07-D |
> | default.reconciled | State GET succeeds after uncertain mutation. Show actual association/absence at read with persistent unknown previous-operation notice and Check again. Subsequent deliberate action uses reconciled state. | ChannelConfiguration, ProfileSummary, ProfileSearchForm, StatusNotice, Native button | WF-07-G |
— `screens.md §Screens, SCR-07 states: success.saved, success.unlinked, default.reconciled, abridged` · full text: [screens.md](../screens.md)

> | error.forbidden | 403 matches.access_denied (role or signed-channel mismatch). Close any roster presentation and show “Roster access denied for this channel.” without revealing reasons involving another channel (AC-09). | DesktopRosterOverlay, MobileRosterView, RosterStatus, StatusNotice | WF-08-B / WF-08-C |
> | success.recovered | A valid successful authorized current-channel read returns applicable state. Clear denial and enter SCR-01/SCR-04 with lists initially closed if eligible, otherwise ordinary/temporary hidden state (US-03/07). | DesktopRosterOverlay, TeamEdgeTrigger, MobileRosterView, ExtensionView, Native button, RosterStatus | WF-01-A / WF-01-B / WF-04-A / WF-04-C |
— `screens.md §Screens, SCR-08 states: error.forbidden, success.recovered, abridged` · full text: [screens.md](../screens.md)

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

- `POST /api/v1/matches/faceit/webhook` (`receiveFaceitNotification`), independent `X-Faceit-Webhook-Token`, streamed cap 1048576 bytes.
- Required supported event keys: event, payload; payload.id opaque nonblank string 1–256 characters. Event names: match_object_created, match_status_configuring, match_status_ready, match_status_finished, match_status_cancelled, match_status_aborted. Optional metadata: event_id, timestamp, transaction_id, retry_count, version, optional participant hints in payload.teams. Additional provider fields tolerated; unsupported well-shaped event ignored.
- Normalized receipt identity (event ID or source timestamp fallback plus match/event semantics) is retained through MVP. No caller-generated Idempotency-Key header.
- Responses: `204` empty acknowledgement (Cache-Control), `400` `matches.invalid_notification_json` (Cache-Control), `401` `matches.invalid_webhook_token` (Cache-Control), `413` `matches.notification_too_large` (Cache-Control), `422` `matches.invalid_notification` (Cache-Control), `429` `matches.webhook_rate_limited` (Cache-Control, Retry-After), `503` `matches.webhook_unavailable / matches.webhook_storage_unavailable` (Cache-Control).
— `contracts/openapi.yaml §paths/components, operationId receiveFaceitNotification, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

## Acceptance criteria

### AC-01 — happy

> **Given** a Broadcaster's Twitch channel links a pre-enrolled test player and the linked player starts a regular FACEIT CS2 match whose lifecycle notifications are delivered
>
> **When** the match is confirmed to be in gameplay with a complete match roster containing the linked FACEIT Player ID
>
> **Then** the channel's current match becomes available automatically through two desktop team icons and two team selectors in the opened mobile extension, without any match entry or additional broadcaster action.
— `spec.md §5, AC-01, verbatim` · full text: [spec.md](../spec.md)

### AC-04 — happy

> **Given** a current match and its complete match roster are already known to the extension
>
> **When** a Viewer joins the stream or reloads the extension during gameplay
>
> **Then** both desktop team icons are available with their panels initially closed, or both mobile team selectors are available with neither player list expanded when the mobile extension opens. The Viewer can reveal the corresponding current team without waiting for another match lifecycle notification or a new match.
— `spec.md §5, AC-04, verbatim` · full text: [spec.md](../spec.md)

### AC-05 — happy

> **Given** two Viewers are watching the same channel during a current match and the interacting Viewer uses the desktop overlay
>
> **When** one Viewer hovers over either team icon, moves the pointer into the opened team panel, and then moves it outside the icon and panel
>
> **Then** that Viewer's team panel opens from the corresponding edge, stays open while the pointer is over the icon or panel, and closes when the pointer leaves both. The other Viewer's panel state is unaffected and both viewers are associated with the same current match.
— `spec.md §5, AC-05, verbatim` · full text: [spec.md](../spec.md)

### AC-05b — happy

> **Given** a mobile Viewer has opened the extension for a current match and a second Viewer watches the same channel on either supported surface
>
> **When** the mobile Viewer taps a team selector, taps that selector again or dismisses the team list, or switches to the other team
>
> **Then** the selected five-player list opens, closes to the two-selector view, or switches as appropriate. The selection is local to that Viewer and the second Viewer's state is unaffected. Closing and reopening the mobile extension begins again with neither team list expanded.
— `spec.md §5, AC-05b, verbatim` · full text: [spec.md](../spec.md)

### AC-06 — happy

> **Given** the current match's desktop team icons or mobile team selectors are available, with a team list open or closed
>
> **When** FACEIT confirms a terminal outcome for that match, including through an authenticated, valid terminal notification identifying that match
>
> **Then** the extension clears the match, hides both desktop team icons, removes the mobile team selectors, and closes any open team panel or mobile player list for existing and newly joining viewers. A valid authenticated terminal notification for that match is sufficient for clearing it even if a subsequent details retrieval fails. Viewers no longer see nicknames from the ended match.
— `spec.md §5, AC-06, verbatim` · full text: [spec.md](../spec.md)

### AC-08 — cross-context

> **Given** a Broadcaster's channel link refers to a profile with a current match
>
> **When** the Broadcaster replaces or unlinks the saved profile
>
> **Then** viewers of that channel stop receiving the prior profile's roster and any open desktop or mobile list showing it is cleared, including after subsequent notifications for the old profile. If the new linked profile has a known current match, its desktop team icons and mobile team selectors become available with their lists closed. Other channels linked to either profile retain their own associations.
— `spec.md §5, AC-08, verbatim` · full text: [spec.md](../spec.md)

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

- [ ] Use a disposable migrated loopback EBS fixture with synthetic signed contexts and injected FACEIT clock/events, exercising actual roster and existing configuration APIs from real frontend controller/views. Verify both packaged entries and separate session-local state.
- [ ] Exercise two linked profiles, initial/ongoing availability, desktop left/right hover→panel→exit, mobile tap/switch/dismiss/reopen, terminal/replace/link removal, wrong channel refusal, transient grace, deadline and recovery. Record measured local targets including p95 availability/clear ≤10s after accepted/eligible events and p95 UI response ≤500ms, with independently paced sessions.
- [ ] Run full repository backend/frontend tests, builds and lint using existing documented commands. Update local/hosted setup instructions for separate callback credential, migrations, environment settings and three entries without storing secrets.
- [ ] Write verification.md with actual local evidence and hosted checklist: pre-enrolled real test player journeys for both profiles, native desktop highlight/visibility, mobile chat area, exact host binding and authorization, real gameplay start latency and follow-up e2e bound, provider quota/security review. If live credentials/host enrollment are unavailable record precise pending external evidence and owner. Never claim hosted acceptance from synthetic fixtures.

## Edge cases

| Case | Behaviour |
|---|---|
| One viewer opens/dismisses list while another watches | Other view's selection unchanged and current channel roster shared. |
| Provider or EBS outage during visible list | Fixed provider grace vs independent 3s read deadline hides at correct boundary. |
| Hosted tests not accessible in local environment | Record actual local results and specific pending hosted checks; do not assert release readiness. |

## Definition of Done

- [ ] Integrated local EBS/viewer acceptance tests and repository gates pass, actual local latency results and real-player/hosted evidence or precise pending external verification are recorded.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
