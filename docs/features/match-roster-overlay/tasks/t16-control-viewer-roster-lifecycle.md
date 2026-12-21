---
id: "T16"
title: "Implement one shared viewer polling and freshness controller"
layer: "ui"
deps: ["T14", "T15"]
blocks: ["T17", "T18"]
acs: ["AC-04", "AC-06", "AC-07b", "AC-08", "AC-09", "AC-12", "AC-12b"]
files_hint: ["extension/src/viewer/useRosterController.ts", "extension/src/viewer/useRosterController.test.tsx"]
owner: "Frontend Lead"
estimate: "8h"
context_budget: "L"   # justified: one shared controller owns the intertwined auth, visibility, read deadline and grace transitions
status: "done"
step: "COMMIT"
---

# T16 — Implement one shared viewer polling and freshness controller

## Place in the sequence

- **Blocked by:** T14 — Share Twitch frontend authorization and package desktop and mobile entries, T15 — Implement typed roster HTTP client and defensive response decoding.
- **Blocks:** T17 — Render desktop edge icons, five-player panels and requested status, T18 — Render mobile selectors and one expanded five-player list.
- **Wave:** 3 (dependency depth, shared-file lanes serialize overlapping changes).
- **Lane:** Own lane. No shared planned files with other tasks..

## Why (user story)

> **As a** Viewer
>
> **I want** to open the stream during an already discovered current match and immediately have both team selections available on my viewer surface
>
> **So that** I can identify players even if I missed the match start.
— `spec.md §4, US-03, verbatim` · full text: [spec.md](../spec.md)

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

Keep viewer snapshots current and fail closed across authorization changes, stalled reads, grace expiry, host visibility and match/link revisions.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> src/viewer/                         Shared authorized roster controller plus desktop and mobile presentation
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Team panel interaction latency | p95 ≤ 500 ms from desktop hover or mobile team tap until the selected team is visible, and from desktop pointer exit or mobile dismissal until it is closed | Measure hover, tap, pointer-exit and dismissal latency in the local viewer interaction exercise with known eligible roster state. |
> | Temporary-failure freshness | ≤ 60 s from the first unsuccessful verification of a previously confirmed current roster during one continuous interruption | Inject successive failed verification attempts and verify that desktop and mobile roster controls and any open lists disappear by the original deadline unless an eligible confirmation arrives. Check earlier invalidation by a terminal outcome, channel-link change, superseding match or contradictory roster. |
> | Concurrent viewers | ≥ 10 local viewer sessions across at least two channels, including both desktop and mobile viewer contexts and two viewers of one channel | Exercise concurrent reads and independent desktop hover, pointer exit, and mobile selection and dismissal interactions |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> loop Immediate read and every three seconds while visible with one request in flight
> V->>V: Accept current generation and reset lists on player or match identity change
> opt Three-second read deadline expires or context changes while a read is in flight
— `sad.md §6, US-03/07 — Read the authorized current snapshot, abridged` · full text: [sad.md](../sad.md)

> V->>V: Maintain conservative local expiry and current eligible selection
> opt Local grace or three-second authorized-read deadline expires
> alt Eligible same match recovered before expiry
— `sad.md §6, US-07 — Bound temporary unavailability and recover known matches, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Option 1, confirmed by the project owner. An authorized visible viewer reads immediately on entry, after an auth-context change and after visibility restoration, then at three-second intervals. Allow at most one in-flight poll per mounted viewer, with an owner-approved three-second end-to-end client deadline covering network and response decoding; abort on expiry and ignore late completion. A timeout clears the displayed roster just as an unsuccessful EBS read does, even when the prior roster was healthy. Resume polling or retry after the applicable backoff until a successful authorized snapshot is received. Polls read the canonical committed snapshot only, without contacting FACEIT. Suspend polling when the host hides the viewer or the mobile view unmounts, and reconcile on reopen. Apply fresh token and context generation to each request; abort/ignore obsolete responses. Do not cache protected results in browser or intermediaries.
— `adr/0002-poll-channel-roster-state-every-three-seconds.md §Decision outcome, ADR 0002, abridged` · full text: [0002-poll-channel-roster-state-every-three-seconds.md](../adr/0002-poll-channel-roster-state-every-three-seconds.md)

> Return the current match identity and eligibility/failure state including the remaining grace interval when applicable. The server enforces expiry at read time; the client schedules local hiding using the remaining grace interval conservatively measured from request start so it cannot exceed the server deadline. A valid newer response can restore visibility. When channel context becomes invalid or a roster read itself fails, clear displayed data and surface an appropriate hidden/unavailable state until a successful authorized read. This distinct failure path does not extend the FACEIT grace period. Verify a hung-read case with an unresolved transport promise from a previously healthy snapshot and ensure deadline expiry clears and later successful authorized reads restore the correct state. Reset the selected team when the match or linked player changes, becomes ineligible or the host is reopened.
— `adr/0002-poll-channel-roster-state-every-three-seconds.md §Decision outcome, ADR 0002, abridged` · full text: [0002-poll-channel-roster-state-every-three-seconds.md](../adr/0002-poll-channel-roster-state-every-three-seconds.md)

> **Chosen:** Option 1, confirmed by the project owner. Declare `backend-service` and `web-frontend` as the two owned deployable surfaces. The web frontend is a Vite-built SPA package with existing `config.html`, desktop `viewer.html` and new `mobile.html` paths. Twitch hosts both viewer entries; its native mobile application is an external host. Keep the selected-team state in React per mounted viewer, with no global state store or client-side routing needed for this feature. Use explicit entry/platform consistency checks rather than user-agent guesswork.
— `adr/0001-share-react-viewer-core-across-twitch-surfaces.md §Decision outcome, ADR 0001, abridged` · full text: [0001-share-react-viewer-core-across-twitch-surfaces.md](../adr/0001-share-react-viewer-core-across-twitch-surfaces.md)

> | Slow or contradictory in-flight results after terminal/newer match | High | Match terminal monotonicity, claim generation and per-player start high-water in atomic transactions; explicit tests for delayed, duplicate and terminal-first events, same-match recovery and different-player independence. | Tech Lead |
> | Twitch hosted desktop/menu highlight and mobile integration | High | Official documentation establishes the platform primitives; verify actual native desktop visibility/menu interaction, authorized read context and mobile hosting/selection/closure on supported Twitch clients before feature acceptance. | Tech Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

> | loading.authorization | Wait for current signed Twitch context on initial entry, auth change or restored visibility. No protected content (US-03/07). | DesktopRosterOverlay | WF-01-B |
> | loading.snapshot | First, reopened or changed-context read pending. Keep video clear until eligible success (AC-04/09). | DesktopRosterOverlay | WF-01-B |
> | loading.refresh | Regular poll pending on valid current snapshot. Keep choices and open list only within established eligibility/read deadlines. No spinner obscures video (ADR 0002). | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A / WF-02-A / WF-03-A |
> | default.grace | GET 200 temporarily_unavailable with eligible roster and positive grace. Retain both icons and still-valid selection. Offer status only through native highlight (AC-12b). | DesktopRosterOverlay, TeamEdgeTrigger, NEW: RosterStatus, StatusNotice | WF-01-A / WF-06-A |
> | error.grace_expired | Local or server original grace reaches zero, or read loses eligibility. Clear choices and lists immediately without waiting for next poll (AC-12b). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-01-B / WF-06-B |
> | error.read | 500 storage_read_failed, 503 authorization_unavailable, transport/parse/invalid snapshot or three-second deadline expiry. Hide prior roster, apply safe retry and status (ADR 0002, US-07). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-01-B / WF-06-C |
> | error.rate_limit | 429 roster_rate_limited. Clear previous roster and observe Retry-After before retry (ADR 0007). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-01-B / WF-06-C |
> | error.authorization | 401 invalid_token, 403 access_denied or invalid current context. Cancel old generation, clear roster, use SCR-08 (AC-09). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-08-A / WF-08-B |
> | hidden | Twitch hides overlay or viewer leaves. Stop polling, clear selection/status and release hit regions (AC-05, ADR 0002). | DesktopRosterOverlay | WF-01-B |
> | success.replaced | Authorized response confirms newer match or different linked player with eligible roster. Replace choices and start both lists closed (AC-07b/08). | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A |
> | success.recovered | Valid recovery after hidden state starts both lists closed. Same identity recovered within still-valid grace keeps current hover/focus selection (AC-12b). | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A / WF-02-A / WF-03-A |
— `screens.md §Screens, SCR-01 states: loading.authorization, loading.snapshot, loading.refresh, default.grace, error.grace_expired, error.read, error.rate_limit, error.authorization, hidden, success.replaced, success.recovered, abridged` · full text: [screens.md](../screens.md)

> | loading.authorization | Extension opens or context changes and waits for verified Twitch authorization. Show “Checking Twitch authorization…” and no choices (US-03/07). | MobileRosterView, ExtensionView, StatusNotice | WF-04-B |
> | loading.snapshot | Authorized first/reopen read pending. Show “Loading roster…” without selectors until eligible read (AC-04). | MobileRosterView, ExtensionView, StatusNotice | WF-04-B |
> | loading.refresh | Regular authorized poll pending with current eligible state. Keep selectors/current list inside read and grace deadlines, no unnecessary loading flicker. | MobileRosterView, ExtensionView, Native button | WF-04-A / WF-05-A |
> | default.grace | Temporarily unavailable but previous roster remains eligible with positive grace. Retain selectors or current selected list. Show temporary status inline (AC-12b). | MobileRosterView, ExtensionView, Native button, RosterStatus, StatusNotice | WF-04-A / WF-05-A / WF-06-D |
> | error.grace_expired | Local or server grace expires, earlier invalidity clears if relevant. Clear selectors/list, temporary status when failure remains (AC-12b). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-E / WF-04-C |
> | error.read | 500 storage_read_failed, 503 authorization_unavailable or transport/invalid response/three-second deadline. Clear roster and show temporary roster read failure (ADR 0002, US-07). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-F |
> | error.rate_limit | 429 roster_rate_limited. Hide roster and show safe retry guidance while backoff active (ADR 0007). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-F |
> | error.authorization | 401, 403 or invalid context. Clear all protected content and show SCR-08 notice (AC-09). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-08-C |
> | hidden | Mobile extension closed or host hides/unmounts view. Stop polling, clear selection, no extension content overlays stream (AC-05b/12). | MobileRosterView | WF-04-D |
> | success.recovered | Authorized eligible recovery from hidden/invalid state starts closed. Same still-valid identity during grace can preserve selected list (AC-12b). | MobileRosterView, ExtensionView, Native button | WF-04-A / WF-05-A |
— `screens.md §Screens, SCR-04 states: loading.authorization, loading.snapshot, loading.refresh, default.grace, error.grace_expired, error.read, error.rate_limit, error.authorization, hidden, success.recovered, abridged` · full text: [screens.md](../screens.md)

> | loading.reauthorize | Fresh host context or reopen after denial. No previous roster while new authorization and snapshot pending. | DesktopRosterOverlay, MobileRosterView, StatusNotice | WF-01-B / WF-04-B |
> | success.recovered | A valid successful authorized current-channel read returns applicable state. Clear denial and enter SCR-01/SCR-04 with lists initially closed if eligible, otherwise ordinary/temporary hidden state (US-03/07). | DesktopRosterOverlay, TeamEdgeTrigger, MobileRosterView, ExtensionView, Native button, RosterStatus | WF-01-A / WF-01-B / WF-04-A / WF-04-C |
— `screens.md §Screens, SCR-08 states: loading.reauthorize, success.recovered, abridged` · full text: [screens.md](../screens.md)

> - **Refresh.** On entry, reload, reopen, restored host visibility or authorized context change perform an immediate read, then every three seconds while visible with one in-flight request and a three-second end-to-end deadline. Keep an already eligible snapshot and its valid local selection during an ordinary in-flight refresh, bounded by the existing grace timer and read deadline. Initial, reopened or changed context has no prior display. Clear displayed roster on failed read, invalid response, timeout, denied current context or obsolete authorization. Back off 429 using Retry-After. Abort/discard obsolete generation responses and stop polling when the host hides the viewer or mobile closes. Reevaluate visibility and eligibility from a successful current-generation read.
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

### AC-04 — happy

> **Given** a current match and its complete match roster are already known to the extension
>
> **When** a Viewer joins the stream or reloads the extension during gameplay
>
> **Then** both desktop team icons are available with their panels initially closed, or both mobile team selectors are available with neither player list expanded when the mobile extension opens. The Viewer can reveal the corresponding current team without waiting for another match lifecycle notification or a new match.
— `spec.md §5, AC-04, verbatim` · full text: [spec.md](../spec.md)

### AC-06 — happy

> **Given** the current match's desktop team icons or mobile team selectors are available, with a team list open or closed
>
> **When** FACEIT confirms a terminal outcome for that match, including through an authenticated, valid terminal notification identifying that match
>
> **Then** the extension clears the match, hides both desktop team icons, removes the mobile team selectors, and closes any open team panel or mobile player list for existing and newly joining viewers. A valid authenticated terminal notification for that match is sufficient for clearing it even if a subsequent details retrieval fails. Viewers no longer see nicknames from the ended match.
— `spec.md §5, AC-06, verbatim` · full text: [spec.md](../spec.md)

### AC-07b — domain invariant

> **Given** a linked profile has one confirmed current match and FACEIT subsequently confirms a distinct eligible match involving that profile with a later gameplay start time
>
> **When** the newer confirmed match becomes eligible while the older match has no confirmed terminal outcome
>
> **Then** the extension replaces the older match with the newer one and clears any open desktop panel or mobile player list for the older match. Both new desktop team icons and mobile team selectors are available with their lists closed. Later notifications or verification results for the older match do not restore it or clear the newer match. When the source does not establish that a candidate is newer, the previously confirmed current match remains selected while it is eligible. A distinct candidate with an equal, earlier or indeterminate gameplay start cannot replace the player's latest confirmed match even after that prior match loses eligibility or terminates. Retain the player's latest confirmed start for subsequent comparisons. A fresh eligible confirmation of the same latest match can restore its roster while the match is nonterminal and remains the latest confirmed selection.
— `spec.md §5, AC-07b, verbatim` · full text: [spec.md](../spec.md)

### AC-08 — cross-context

> **Given** a Broadcaster's channel link refers to a profile with a current match
>
> **When** the Broadcaster replaces or unlinks the saved profile
>
> **Then** viewers of that channel stop receiving the prior profile's roster and any open desktop or mobile list showing it is cleared, including after subsequent notifications for the old profile. If the new linked profile has a known current match, its desktop team icons and mobile team selectors become available with their lists closed. Other channels linked to either profile retain their own associations.
— `spec.md §5, AC-08, verbatim` · full text: [spec.md](../spec.md)

### AC-09 — authorization

> **Given** a Viewer is authorized for one Twitch channel
>
> **When** the Viewer attempts to read roster state through a different channel identity or change a channel's match or link state
>
> **Then** the action is denied, the other channel's state is protected, and neither channel's saved state changes. Public FACEIT profile information remains independently accessible from FACEIT.
— `spec.md §5, AC-09, verbatim` · full text: [spec.md](../spec.md)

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

- [ ] Implement shared view-local controller using T14 current auth/host context and T15 typed API. Immediate reads for entry, reauthorization and visibility restoration. Poll every three seconds while visible and keep one in flight. Cancel obsolete work and ignore results by generation/token/channel.
- [ ] Enforce independent hard three-second end-to-end deadline including unresolved promise or decoding even when transport does not honor abort. Clear previous data on failed read or unusable context. Back off valid 429 retry guidance and pause when hidden.
- [ ] Track identity revision (channel, linked player, match), reset signal on changed/hidden/invalid state, and keep local presentation selection limited to current identity. Maintain conservative original grace deadline from request-start + remaining ms and do not extend within continuous interruption. Clear exactly by deadline without new poll and reset only after valid recovery.
- [ ] Test controlled clock and unresolved request, ignored late result, context switch, no overlapping polls, host hide/reopen, retry backoff, healthy/temporary transitions, exact grace expiry and recovery/new match state reset.

## Edge cases

| Case | Behaviour |
|---|---|
| Hung request after healthy state | Hide at 3-second bound even if fetch promise never settles. |
| Repeated grace reads with latency | Earlier local deadline cannot move later during same outage. |
| New authorized context or host reopen | Discard old data; new eligible choices start collapsed. |
| Same eligible identity confirmed during unexpired grace | Restore normal state without forced loss of valid local selection. |

## Definition of Done

- [ ] Fake-timer/controller tests verify independent read and grace deadlines, backoff, visibility/generation race safety, one in-flight read and correct identity reset.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
