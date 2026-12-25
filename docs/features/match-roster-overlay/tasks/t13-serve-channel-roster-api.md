---
id: "T13"
title: "Serve the authorized roster read and publish match API schemas"
layer: "ports"
deps: ["T3", "T10", "T11", "T12"]
blocks: ["T19"]
acs: ["AC-04", "AC-08", "AC-09", "AC-11", "AC-12", "AC-12b", "AC-13"]
files_hint: ["backend/app/matches/routes.py", "backend/app/matches/schemas.py", "backend/app/matches/errors.py", "backend/app/matches/__init__.py", "backend/app/channels/errors.py", "backend/app/main.py", "backend/tests/test_match_roster_api.py"]
owner: "Backend Lead"
estimate: "6h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T13 — Serve the authorized roster read and publish match API schemas

## Place in the sequence

- **Blocked by:** T3 — Share backend Twitch claim validation and keep action-specific policies, T10 — Wire lifespan scheduler and independently configured match capabilities, T11 — Resolve current channel roster in one authorized consistent snapshot, T12 — Serve authenticated FACEIT webhook intake contract.
- **Blocks:** T19 — Verify integrated backend match lifecycle and local load targets.
- **Wave:** 7 (dependency depth, shared-file lanes serialize overlapping changes).
- **Lane:** `backend/app/matches/routes.py` with T12; `backend/app/matches/errors.py` with T12; `backend/app/matches/__init__.py` with T10, T12; `backend/app/main.py` with T1, T10.

## Why (user story)

> **As a** Viewer
>
> **I want** to open the stream during an already discovered current match and immediately have both team selections available on my viewer surface
>
> **So that** I can identify players even if I missed the match start.
— `spec.md §4, US-03, verbatim` · full text: [spec.md](../spec.md)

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

Expose an explicit, protected roster snapshot contract to desktop and mobile with channel-specific authorization and safe read errors.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> routes.py                         Planned production webhook and authorized roster read boundary
> app/shared/authorization.py         Planned common JWT claims checks with role/action policies, retaining channel wrapper
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Viewer-state read latency | p95 ≤ 500 ms for ten concurrent local viewer sessions once eligible match state is known | Measure channel-authorized state reads in the local concurrent acceptance exercise |
> | Roster accuracy and isolation | 100% of the planned acceptance cases satisfy roster eligibility, channel isolation and terminal-state invariants | Assert two groups of five distinct player identities, FACEIT team order, linked-player highlight, correct channel, and no resurrection of ended matches |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> - **AuthZ/AuthN impact** — Read current roster state only in the authenticated Twitch channel context of the viewer or broadcaster. Accept match lifecycle notifications only from the configured authenticated FACEIT event source. Existing owner-only channel-link permissions continue to govern configuration.
>   - Cross-channel read or mutation — deny attempts outside the authorized channel or role.
>   - Forged, malformed or replayed notifications — reject unauthenticated or malformed notifications and make repeated or outdated legitimate notifications harmless.
— `spec.md §6.1, authentication, authorization and credential constraints, abridged` · full text: [spec.md](../spec.md)

> S->>S: Verify token signature, expiry, role and channel scope
> alt Channel read quota exceeded
> S->>D: Read channel link, player selection, canonical match, membership and freshness in one snapshot
> S-->>V: Return source-ordered teams, own linked-player highlight and freshness
— `sad.md §6, US-03/07 — Read the authorized current snapshot, abridged` · full text: [sad.md](../sad.md)

> S->>S: Verify scope and action-specific role policy
> S-->>V: Deny without protected data or saved-state mutation
— `sad.md §6, US-07 — Reject untrusted input and invalidate contradictory rosters, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Option 1, confirmed by the project owner. Reuse the current base64-decoded Twitch secret and HS256 verification, exp and channel validation in one shared verifier. Keep the existing `TwitchAuthorization.verify`/owner-channel contract owner-only. A separate roster-read policy accepts signed `viewer`, `moderator` or `broadcaster` roles scoped to the token's own `channel_id`. Reject missing/invalid/expired claims, `external` or unknown roles and mismatched requested channel; do not grant configuration permissions to the read roles. Derive persistence scope from verified claims. No identity linking or durable viewer ID is needed. Exclude private profile proof data and any third-party credentials from roster responses.
— `adr/0006-share-token-validation-and-separate-authorization-policies.md §Decision outcome, ADR 0006, abridged` · full text: [0006-share-token-validation-and-separate-authorization-policies.md](../adr/0006-share-token-validation-and-separate-authorization-policies.md)

> **Chosen:** Option 1, confirmed by the project owner. Implement separate in-memory rolling windows in the single process: per verified channel roster read admission of 300 per minute, and global per configured authenticated webhook source admission of 120 valid notifications per minute, including duplicates. Apply read limits after successful authentication and scope checks and before resource access; apply callback authentication, bounded body and minimum shape validation before charging the valid source. Denied reads or callback overload produce retry guidance and no protected data or state mutation. Back off viewer polls on throttling. Never acknowledge a webhook as accepted when durable receipt/terminal disposition did not commit. No undocumented guarantee of FACEIT redelivery is assumed for overloaded calls, so record admission rejection counts and investigate even one rejection during the test phase.
— `adr/0007-limit-viewer-and-webhook-traffic-separately.md §Decision outcome, ADR 0007, abridged` · full text: [0007-limit-viewer-and-webhook-traffic-separately.md](../adr/0007-limit-viewer-and-webhook-traffic-separately.md)

> Return the current match identity and eligibility/failure state including the remaining grace interval when applicable. The server enforces expiry at read time; the client schedules local hiding using the remaining grace interval conservatively measured from request start so it cannot exceed the server deadline. A valid newer response can restore visibility. When channel context becomes invalid or a roster read itself fails, clear displayed data and surface an appropriate hidden/unavailable state until a successful authorized read. This distinct failure path does not extend the FACEIT grace period. Verify a hung-read case with an unresolved transport promise from a previously healthy snapshot and ensure deadline expiry clears and later successful authorized reads restore the correct state. Reset the selected team when the match or linked player changes, becomes ineligible or the host is reopened.
— `adr/0002-poll-channel-roster-state-every-three-seconds.md §Decision outcome, ADR 0002, abridged` · full text: [0002-poll-channel-roster-state-every-three-seconds.md](../adr/0002-poll-channel-roster-state-every-three-seconds.md)

> | Shared authorization refactor widens private access or emits credential material | High | Preserve owner-only route interface and tests; separate roster role policy and webhook credential, deny forged scopes/roles before access, redact logs, conduct required security review before feature acceptance. | Security Lead |
> | Aggregate provider quota and public release traffic | Open question | Provisional local/hosted-test policy approved in ADR 0005 and ADR 0007. Confirm aggregate FACEIT request allowance including existing configuration calls, actual throttle behavior and production viewer/notification traffic before public-release verification. | Tech Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

**Fallback:** If an inlined slice is insufficient, ambiguous or contradicts the current code, read the full named artifact. The upstream text and verified repository behavior are authoritative. Do not invent missing requirements.

## Data delta

No DB changes. The following persisted fields are the input/output mapping or state touched by this task.

| Entity | Columns (type, constraint) |
|---|---|
| `channel_links` | `twitch_channel_id` TEXT (PK, NOT NULL); `faceit_player_id` TEXT (NOT NULL); `faceit_nickname` TEXT (NOT NULL); `faceit_profile_url` TEXT (NOT NULL) |
| `match_roster_players` | `faceit_match_id` TEXT (PK part, NOT NULL, composite FK part); `faceit_player_id` TEXT (PK part, NOT NULL); `team_position` INTEGER (NOT NULL, composite FK part); `player_position` INTEGER (NOT NULL); `nickname` TEXT (NOT NULL) |
| `matches` | `faceit_match_id` TEXT (PK, NOT NULL); `lifecycle_state` TEXT (NOT NULL); `gameplay_started_at` INTEGER (nullable); `roster_valid` INTEGER (NOT NULL); `last_eligible_verified_at_ms` INTEGER (nullable); `first_failure_at_ms` INTEGER (nullable); `terminal_observed_at_ms` INTEGER (nullable); `requires_recheck` INTEGER (NOT NULL) |
| `player_match_selections` | `faceit_player_id` TEXT (PK, NOT NULL); `latest_faceit_match_id` TEXT (NOT NULL, FK → `matches(faceit_match_id)`); `latest_started_at` INTEGER (NOT NULL) |
— `data-model.md §Entities, channel_links, match_roster_players, matches, player_match_selections, abridged` · full text: [data-model.md](../data-model.md)

> | `channel_links` PK (existing) | `twitch_channel_id` | US-03/06/07 authorized current snapshot and unchanged channel configuration. |
> | `match_roster_players` PK | `faceit_match_id, faceit_player_id` | US-03/07 linked player membership check and distinct players within match; AC-11/13. |
> | `match_roster_players` UNIQUE | `faceit_match_id, team_position, player_position` | US-02/03 ordered team members, unique positions, team composite FK indexed. |
— `data-model.md §Indexes, matching query/index rules, abridged` · full text: [data-model.md](../data-model.md)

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

### AC-13 — cross-context

> **Given** a FACEIT profile is linked to multiple Twitch channels or separate profiles are linked to different channels
>
> **When** an eligible match is discovered or ends for a linked FACEIT Player ID
>
> **Then** every channel currently linked to a participant in that match receives its corresponding current match state, while channels linked to non-participants are unaffected. Every channel uses the same FACEIT team order for a given match and highlights its own linked player.
— `spec.md §5, AC-13, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Mount GET /api/v1/channels/{channel_id}/match-roster, verify signed JWT and read-only role for exact channel before admission/store access. Enforce 300 authorized reads/rolling minute/channel and return Retry-After on local 429.
- [ ] Use T11 projection via verified channel scope, thread-offload DB access, validate closed response model and exact membership/domain constraints. Provide all three snapshot schema families and no-store response. Provider failure is a typed 200 available-grace or hidden temporary state, not direct provider lookup.
- [ ] Implement 401/403/429/500/503 matches.* structured detail response and appropriate headers, preserve existing channel-specific errors and owner policy (including validation dispatch). Publish OpenAPI operation IDs and response/security shape consistent with feature contract.
- [ ] Test HTTP role/channel isolation, missing or invalid context, admission, malformed/partial read protection, all response states and headers/error codes. Assert no FACEIT call or mutation from viewer polling and existing configuration API regressions.

## Edge cases

| Case | Behaviour |
|---|---|
| Valid viewer token with other channel | 403 before quota/store. |
| Authorized roster unavailable due to FACEIT | 200 hidden or positive eligible grace, safe state only. |
| Storage read unable to establish snapshot | 500 no-store, no prior protected roster data. |
| Exhausted read quota | 429 with safe Retry-After, no provider access. |

## Definition of Done

- [ ] Live local FastAPI route/contract tests pass all roster snapshot and error variants, auth/quota/isolation, no provider I/O, and channel contract regressions.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
