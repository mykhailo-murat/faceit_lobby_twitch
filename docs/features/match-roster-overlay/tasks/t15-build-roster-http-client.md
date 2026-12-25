---
id: "T15"
title: "Implement typed roster HTTP client and defensive response decoding"
layer: "ui"
deps: ["T14"]
blocks: ["T16"]
acs: ["AC-03b", "AC-03c", "AC-09", "AC-11", "AC-12b"]
files_hint: ["extension/src/viewer/api.ts", "extension/src/viewer/api.test.ts", "extension/src/shared/ebsOrigin.ts", "extension/src/config/api.ts", "extension/src/config/api.test.ts"]
owner: "Frontend Lead"
estimate: "5h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T15 — Implement typed roster HTTP client and defensive response decoding

## Place in the sequence

- **Blocked by:** T14 — Share Twitch frontend authorization and package desktop and mobile entries.
- **Blocks:** T16 — Implement one shared viewer polling and freshness controller.
- **Wave:** 2 (dependency depth, shared-file lanes serialize overlapping changes).
- **Lane:** Own lane. No shared planned files with other tasks..

## Why (user story)

> **As a** Viewer
>
> **I want** to inspect either team by hovering its desktop icon or selecting the team in the mobile extension, and recognize the linked FACEIT profile during gameplay
>
> **So that** I know who is playing in the match I am watching.
— `spec.md §4, US-02, verbatim` · full text: [spec.md](../spec.md)

> **As a** Viewer
>
> **I want** the overlay to present confirmed match data associated with the Twitch channel I am watching
>
> **So that** other channels, incomplete rosters and untrusted notifications cannot mislead me.
— `spec.md §4, US-07, verbatim` · full text: [spec.md](../spec.md)

Give the shared viewer controller a single validated channel-scoped read with strict response state, ordered complete team and error decoding.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> src/viewer/                         Shared authorized roster controller plus desktop and mobile presentation
> src/shared/                        Promote compatible authorization and HTTP/origin utilities; existing UI primitives/tokens
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Roster accuracy and isolation | 100% of the planned acceptance cases satisfy roster eligibility, channel isolation and terminal-state invariants | Assert two groups of five distinct player identities, FACEIT team order, linked-player highlight, correct channel, and no resurrection of ended matches |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> - **AuthZ/AuthN impact** — Read current roster state only in the authenticated Twitch channel context of the viewer or broadcaster. Accept match lifecycle notifications only from the configured authenticated FACEIT event source. Existing owner-only channel-link permissions continue to govern configuration.
>   - Cross-channel read or mutation — deny attempts outside the authorized channel or role.
>   - Forged, malformed or replayed notifications — reject unauthenticated or malformed notifications and make repeated or outdated legitimate notifications harmless.
— `spec.md §6.1, authentication, authorization and credential constraints, abridged` · full text: [spec.md](../spec.md)

> V->>S: Request current roster for authorized channel
> S-->>V: Return source-ordered teams, own linked-player highlight and freshness
> S-->>V: Return scoped ordinary or unavailable state
— `sad.md §6, US-03/07 — Read the authorized current snapshot, abridged` · full text: [sad.md](../sad.md)

> Return the current match identity and eligibility/failure state including the remaining grace interval when applicable. The server enforces expiry at read time; the client schedules local hiding using the remaining grace interval conservatively measured from request start so it cannot exceed the server deadline. A valid newer response can restore visibility. When channel context becomes invalid or a roster read itself fails, clear displayed data and surface an appropriate hidden/unavailable state until a successful authorized read. This distinct failure path does not extend the FACEIT grace period. Verify a hung-read case with an unresolved transport promise from a previously healthy snapshot and ensure deadline expiry clears and later successful authorized reads restore the correct state. Reset the selected team when the match or linked player changes, becomes ineligible or the host is reopened.
— `adr/0002-poll-channel-roster-state-every-three-seconds.md §Decision outcome, ADR 0002, abridged` · full text: [0002-poll-channel-roster-state-every-three-seconds.md](../adr/0002-poll-channel-roster-state-every-three-seconds.md)

> Move the frontend Helper subscription and compatible claim-decoding utilities to a shared module with the previous config interface preserved. Browser claims guide presentation only. Keep tokens in memory, replace on Helper refresh, verify each service read, and cancel work or hide on invalidated context. Map match-specific auth and provider failures without leaking channel configuration or weakening existing owner endpoint error conventions.
— `adr/0006-share-token-validation-and-separate-authorization-policies.md §Decision outcome, ADR 0006, abridged` · full text: [0006-share-token-validation-and-separate-authorization-policies.md](../adr/0006-share-token-validation-and-separate-authorization-policies.md)

> | Shared authorization refactor widens private access or emits credential material | High | Preserve owner-only route interface and tests; separate roster role policy and webhook credential, deny forged scopes/roles before access, redact logs, conduct required security review before feature acceptance. | Security Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

> | default | GET 200 available and authorized. Show source team 1 left and team 2 right, both panels closed (AC-01/03/04/13). | NEW: DesktopRosterOverlay, NEW: TeamEdgeTrigger | WF-01-A |
> | default.grace | GET 200 temporarily_unavailable with eligible roster and positive grace. Retain both icons and still-valid selection. Offer status only through native highlight (AC-12b). | DesktopRosterOverlay, TeamEdgeTrigger, NEW: RosterStatus, StatusNotice | WF-01-A / WF-06-A |
> | error.read | 500 storage_read_failed, 503 authorization_unavailable, transport/parse/invalid snapshot or three-second deadline expiry. Hide prior roster, apply safe retry and status (ADR 0002, US-07). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-01-B / WF-06-C |
> | error.rate_limit | 429 roster_rate_limited. Clear previous roster and observe Retry-After before retry (ADR 0007). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-01-B / WF-06-C |
> | error.authorization | 401 invalid_token, 403 access_denied or invalid current context. Cancel old generation, clear roster, use SCR-08 (AC-09). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-08-A / WF-08-B |
— `screens.md §Screens, SCR-01 states: default, default.grace, error.read, error.rate_limit, error.authorization, abridged` · full text: [screens.md](../screens.md)

> | default | GET 200 available. Display two team selectors in source order, with neither list expanded (AC-01/03c/04/13). | NEW: MobileRosterView, ExtensionView, Native button | WF-04-A |
> | default.grace | Temporarily unavailable but previous roster remains eligible with positive grace. Retain selectors or current selected list. Show temporary status inline (AC-12b). | MobileRosterView, ExtensionView, Native button, RosterStatus, StatusNotice | WF-04-A / WF-05-A / WF-06-D |
> | error.read | 500 storage_read_failed, 503 authorization_unavailable or transport/invalid response/three-second deadline. Clear roster and show temporary roster read failure (ADR 0002, US-07). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-F |
> | error.rate_limit | 429 roster_rate_limited. Hide roster and show safe retry guidance while backoff active (ADR 0007). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-F |
> | error.authorization | 401, 403 or invalid context. Clear all protected content and show SCR-08 notice (AC-09). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-08-C |
— `screens.md §Screens, SCR-04 states: default, default.grace, error.read, error.rate_limit, error.authorization, abridged` · full text: [screens.md](../screens.md)

> - **Surface/host.** Entry `viewer.html` is the desktop video overlay. Planned `mobile.html` is the Twitch-hosted mobile webview in the chat area. Both use the shared authorized roster controller and explicit entry/platform mode (ADR 0001). Config remains `config.html`. Desktop root is transparent over the video and has no persistent title or opaque full-surface background. Only the visible icons, revealed panel or requested status may occupy video space. Make noninteractive transparent space pointer-pass-through where the host permits it, and verify that underlying video controls and native extension behavior remain usable in the hosted surface. Mobile uses its allotted extension area and never places a fixed overlay over the video.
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

### AC-03b — happy

> **Given** both team icons are available on the desktop overlay for the current match
>
> **When** the Viewer hovers over either team icon
>
> **Then** its team panel opens from the matching edge and occupies approximately one fifth of the video width. The panel identifies that team and displays its five FACEIT nicknames. The left team follows the first team in the FACEIT source order and the right team follows the second team, with the linked player's nickname highlighted wherever it occurs. These assignments remain consistent when gameplay sides change.
— `spec.md §5, AC-03b, verbatim` · full text: [spec.md](../spec.md)

### AC-03c — happy

> **Given** a confirmed current match is available and a Viewer opens the Twitch mobile extension view
>
> **When** the Viewer sees and taps one of the two team selectors
>
> **Then** the mobile view initially offers both teams in FACEIT source order with neither player list expanded. Tapping one selector reveals its five player nicknames and highlights the linked player when present. Tapping the other selector displays its team instead. The selections use the available mobile extension area and the team assignment remains consistent when gameplay sides change.
— `spec.md §5, AC-03c, verbatim` · full text: [spec.md](../spec.md)

### AC-09 — authorization

> **Given** a Viewer is authorized for one Twitch channel
>
> **When** the Viewer attempts to read roster state through a different channel identity or change a channel's match or link state
>
> **Then** the action is denied, the other channel's state is protected, and neither channel's saved state changes. Public FACEIT profile information remains independently accessible from FACEIT.
— `spec.md §5, AC-09, verbatim` · full text: [spec.md](../spec.md)

### AC-11 — domain invariant

> **Given** a discovered match has missing nicknames, duplicate player identities, incorrect team sizes, or does not contain the linked FACEIT Player ID
>
> **When** the match details are evaluated for display in the channel
>
> **Then** no desktop team icons or panels and no mobile team selectors or player lists for that match are available in that channel until the two teams and membership are confirmed. A newer trustworthy successful response that contradicts the previously confirmed roster by reporting invalid team sizes, duplicate or missing player identities, missing or empty nicknames, or absence of the linked player invalidates that roster for the affected channel immediately. This authoritative contradiction is distinct from an unsuccessful or untrusted retrieval in AC-12b. Hide its desktop and mobile roster controls and lists until eligible details are confirmed again. Viewers see no fabricated or partial player list.
— `spec.md §5, AC-11, verbatim` · full text: [spec.md](../spec.md)

### AC-12b — error

> **Given** a current roster has already been confirmed and its channel association is still valid
>
> **When** a verification attempt cannot confirm the existing match because FACEIT is temporarily unavailable
>
> **Then** the last confirmed roster remains available for at most 60 seconds from the first unsuccessful attempt in the current interruption, with temporary unavailability indicated in the extension status. Repeated unsuccessful attempts do not extend this interval. If FACEIT confirms the current eligible roster again within the interval, regular display resumes. Otherwise all desktop team icons and open panels and mobile team selectors and open lists disappear at the deadline and become available again only after eligible current match data has been confirmed. A confirmed terminal notification, link change, superseding match or contradictory newer roster invalidates the previous roster without waiting for the deadline.
— `spec.md §5, AC-12b, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Define exact TypeScript roster contract types and implement GET request to versioned channel scope with current bearer, no-store, redirect denial and caller AbortSignal. Extract compatible HTTPS/loopback origin validator if warranted and update existing config caller atomically in this task.
- [ ] Validate closed expected response states, exact ordered team positions, five names each, ten distinct opaque Player IDs, linked membership, nullable team names and strict positive grace bounds. Reject unexpected or partial data. Do not coerce untrusted values.
- [ ] Decode only known 401/403/429/500/503 matches error envelope/status, validate Retry-After for local limit and represent transport/JSON/invalid response as safe read failure. Do not expose provider text or secrets.
- [ ] Mock request/response fixtures for all states, malformed/foreign/duplicate/wrong-order players, expiry bounds, header/path encoding, redirect/origin/AbortSignal, signed context and configuration API regression.

## Edge cases

| Case | Behaviour |
|---|---|
| Partial or malformed 200 | Reject rather than render incomplete names. |
| Positive grace on wrong state or 0/above 60000 | Reject incompatible snapshot. |
| 429 invalid/missing Retry-After | Handle safe read failure/backoff policy; never permit unbounded timer. |
| Invalid configured origin | Do not send token or request. |

## Definition of Done

- [ ] Vitest roster HTTP/decoder tests pass every typed state, negative contract/authorization case and origin/token safety. Frontend compile remains green.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
