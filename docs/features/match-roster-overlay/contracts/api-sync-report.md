---
status: PASS
owner: "Backend Lead"
updated_at: "2026-12-20"
feature_size: "M"
route: standard
---

# API sync report — match-roster-overlay

## Scope and contract decisions

Inputs found: [spec.md](../spec.md), [SAD §6](../sad.md#6-runtime-view), [data-model.md](../data-model.md), [UX flows](../ux-flows.md), both glossaries and the accepted ADRs. Declared surfaces are backend-service and web-frontend. The interface is HTTP/OpenAPI 3.1 with an asynchronous FACEIT intake and durable in-process verification workflow.

| Method | Resource | Operation |
|---|---|---|
| GET | `/api/v1/channels/{channel_id}/match-roster` | `getChannelRoster` |
| POST | `/api/v1/matches/faceit/webhook` | `receiveFaceitNotification` |

The existing [channel-link contract](../../channel-faceit-link/contracts/openapi.yaml) remains the owner-only interface for configuration preview, replacement, reconciliation and unlink. The new operations belong to the matches module, which currently contains an empty router under `/matches`. At implementation mount the routes at the versioned paths above, use shared verified Twitch claims and separate read-only/owner policies, and register independent webhook authentication and match-specific error mapping. The previous health and configuration endpoints retain their contracts.

The resource paths and state variant names are tactical, versioned interface decisions derived from the architectural boundaries. The single channel roster is always a fixed two-team complete snapshot, so pagination would violate its required atomic completeness. The payload contains only match identity, currently linked player identity, source-ordered team names and five player identities/nicknames per team, plus derived state and fixed remaining grace with its stable interruption-start marker on the grace variant. No private link metadata, selection proof, historical/expired match ID, source payload, provider credentials, scheduler record or viewer interaction state is serialized. GET uses `Cache-Control: no-store`. The client reads immediately and every three seconds while visible, aborts at its three-second deadline and drops old generations. The service performs no per-viewer provider lookup. Provider failure produces an authorized 200 snapshot with unavailable state; loss of the ability to read/authorize the snapshot itself is an error response and hides old data. These choices implement ADRs 0001, 0002, 0004 and 0006.

### Snapshot state projection

| State and shape | Source and consumer behavior |
|---|---|
| `available`, roster present, grace null | Current link, latest match, confirmed ongoing state, matching member, valid roster and freshness. Show two choices, reset lists on revision and preserve still-valid independent interaction. |
| `temporarily_unavailable`, roster present, grace 1–60,000 ms | Previously confirmed and otherwise eligible roster, failure interval not expired. Show temporary status on the supported surface and schedule conservative local expiry from request start. |
| `unconfigured`, roster null, grace null | Current channel link absent. Clear prior choices. |
| `no_match`, roster null, grace null | No confirmed eligible current roster. Includes terminal clearance, irrelevant candidate or previous selection supplanted without an eligible visible roster. No historical match data or failure status. |
| `preparing`, roster null, grace null | Relevant known candidate confirmed ordinarily preparing. Quiet absence. |
| `invalid_roster`, roster null, grace null | Relevant trusted contradictory roster/membership evidence. Clear choices immediately. |
| `temporarily_unavailable`, roster null, grace null | Required verification unavailable with no eligible stored roster, exhausted candidate, missing provider capability or expired grace. Show compact status when applicable. |

A newly superseding eligible match produces an available snapshot with the new identity. Ended and superseded match state remains distinct in canonical storage and is never exposed as an obsolete roster. Repeated failures cannot move the original failure deadline. A failure state without applicable participant evidence contains no candidate identity. A returned roster must contain the linked player exactly once and ten distinct player IDs. JSON Schema enforces the exact team positions, cardinalities and field shapes. Service validation enforces identity uniqueness across teams and linked membership since these cross-value constraints are not expressible directly by ordinary JSON Schema keywords.

### FACEIT callback and verification

The [official FACEIT webhook reference](https://docs.faceit.com/docs/webhooks/) documents callback POST, header authentication and the lifecycle names. Normalization uses the actual envelope keys/shapes seen in the [local verification evidence](../../../faceit-verification.md). Sanitized capture inspection confirmed six real supported notifications containing the keys `event`, `payload`, `event_id`, `timestamp`, `transaction_id`, `retry_count`, `version` and unrelated metadata. The source timestamp was a timezone-bearing date-time string. Local creation events lacked teams, while ready/finish payloads contained team/roster hint arrays. The contract selects only minimum identity, valid optional metadata and usable participant hints, then stores normalized receipt evidence. Extra provider properties are ignored. Invalid optional hint structure alone cannot prevent a valid identified terminal outcome from clearing its match.

The match ID must be a nonblank opaque string, bounded to 256 characters at intake as the API-stage implementation of the bounded identity requirement in ADR 0003 and the data model. The DDL uses TEXT and the application performs validation. No UUID format, numeric identity assumption or case folding was imposed. The body is streamed with a 1 MiB limit. Supported event validation occurs before admission, and valid source requests including duplicates and ignored events share the independent 120/minute quota per ADR 0007.

The callback is authenticated with the independent `FaceitWebhookToken` security scheme instead of the global Twitch bearer scheme. No static or caller-supplied dynamic Idempotency-Key header is added to FACEIT's wire protocol. ADR 0003 and data-model receipt identity explicitly require the provider envelope's event ID or timestamp fallback plus match/event semantics for durable deduplication. Receipts retain identity throughout the MVP without TTL. Valid supported event acknowledgement is 204 after commit, including committed duplicate or distinct late supported event with a durable disposition that preserves existing terminal/high-water rules. Authenticated well-shaped unsupported events receive 204 without state mutation. Unknown commit returns retriable 503 and does not acknowledge acceptance. This maps the previous diagnostic receiver's established 204 response to production durable semantics.

The [events contract](events.md) defines the normalized event mapping, durable due-work handoff, completion, terminal fact, provider detail shape and bounded retries. The external match details endpoint is the documented FACEIT data resource. The local match probes confirmed ongoing matchmaking and five players in each faction. They confirmed ongoing and finished detail states, and events.md names an initial conservative preparation mapping for hosted verification. Provider detail identity, scope, lifecycle, positive start, complete ordered membership and provider failure classification are checked by the integration layer. The [FACEIT Data API reference](https://docs.faceit.com/api/data/#tag/Matches) is the provider-side mapping source. No undocumented provider redelivery guarantee or aggregate quota is assumed. The approved local provider cap and retry policy follow ADR 0005.

## A. Field origins

Confidence **high** indicates a stored model column (normalized for the provider transport where indicated). **Medium** indicates a transient, computed, protocol, error or response-wrapper field explicitly supported by spec, SAD, ADRs, provider envelope evidence or existing conventions. No low-confidence field or added persistence field is needed.

| Operation and field | Origin | Confidence |
|---|---|---|
| `getChannelRoster.path.channel_id` | data-model → channel_links.twitch_channel_id; ADR 0006 claim equality | high |
| `getChannelRoster.request.Authorization` | ADR 0006 and existing channel contract → Twitch JWT | medium |
| `getChannelRoster.response.state` | data-model → matches.lifecycle_state, roster_valid, requires_recheck, match_verification_work.last_outcome/work_state, link and selection membership; spec AC-02/11/12/12b | medium |
| `getChannelRoster.response.roster` | data-model → canonical match, ordered teams/members & player selection through current Channel link; spec AC-01/03/03b/03c/11 | medium |
| `getChannelRoster.response.roster.faceit_match_id` | data-model → matches.faceit_match_id and player_match_selections.latest_faceit_match_id | high |
| `getChannelRoster.response.roster.linked_faceit_player_id` | data-model → channel_links.faceit_player_id and match_roster_players.faceit_player_id, verified membership | high |
| `getChannelRoster.response.roster.teams` | data-model → match_teams with exactly two source positions; AC-03/03b/03c/11 | medium |
| `getChannelRoster.response.roster.teams[].team_position` | data-model → match_teams.team_position | high |
| `getChannelRoster.response.roster.teams[].team_name` | data-model → nullable match_teams.team_name | high |
| `getChannelRoster.response.roster.teams[].players` | data-model → ordered match_roster_players.player_position, exact five entries; AC-03b/03c/11 | medium |
| `getChannelRoster.response.roster.teams[].players[].faceit_player_id` | data-model → match_roster_players.faceit_player_id | high |
| `getChannelRoster.response.roster.teams[].players[].nickname` | data-model → match_roster_players.nickname, validated nonempty | high |
| `getChannelRoster.response.grace_remaining_ms` | Computed from matches.first_failure_at_ms plus fixed 60,000 ms minus current read time under eligibility predicates; ADRs 0002/0005, AC-12b | medium |
| `getChannelRoster.response.grace_started_at_ms` | Stable interruption identity from matches.first_failure_at_ms, present only on grace snapshots; AC-04/12b | medium |
| `getChannelRoster.response.Cache-Control` | ADR 0002 no-store and existing channel error/success conventions | medium |
| `getChannelRoster.response.401.WWW-Authenticate` | Existing bearer HTTP error contract, ADR 0006 | medium |
| `getChannelRoster.response.429.Retry-After` | ADR 0007 rolling per-channel limit and backoff | medium |
| `getChannelRoster.error.detail` | CLAUDE.md, SAD §8 and live channel error envelope | medium |
| `getChannelRoster.error.detail.code` | Match-specific namespace following existing neutral module.error_name convention; authorization, read failure and quota branches | medium |
| `getChannelRoster.error.detail.message` | Sanitized client guidance for applicable read result; spec §6.1 and SAD §8 | medium |
| `receiveFaceitNotification.request.X-Faceit-Webhook-Token` | ADR 0006 and diagnostic header precedent | medium |
| `receiveFaceitNotification.request.Content-Type` | FACEIT callback POST JSON and bounded parsing precedent | medium |
| `receiveFaceitNotification.request.maximum_body_bytes` (boundary) | ADR 0003 existing 1 MiB streaming precedent | medium |
| `receiveFaceitNotification.request.event` | Actual supported provider event name → match_event_receipts.event_type | high |
| `receiveFaceitNotification.request.event_id` | Optional provider identity → match_event_receipts.source_event_id | high |
| `receiveFaceitNotification.request.timestamp` | Optional provider date-time → match_event_receipts.source_timestamp_ms after normalization | high |
| `receiveFaceitNotification.request.transaction_id` | Local observed provider transport metadata; shape-validated when present, neither persisted nor assumed stable dedup identity | medium |
| `receiveFaceitNotification.request.retry_count` | Local observed optional retry counter; SAD §4 / ADR 0003 excludes from dedup | medium |
| `receiveFaceitNotification.request.version` | Local observed optional provider envelope metadata; ignored after shape validation | medium |
| `receiveFaceitNotification.request.payload` | Actual provider match envelope wrapper; supported events require payload object with ID | medium |
| `receiveFaceitNotification.request.payload.id` | Actual provider match key → matches.faceit_match_id and match_event_receipts.faceit_match_id; 256-char API intake boundary | high |
| `receiveFaceitNotification.request.payload.teams` | Optional source hint content → validated roster-member `id` values only into match_candidate_players; never canonical roster | medium |
| `receiveFaceitNotification.request.extra_provider_fields` | Observed app_id, third_party_id and payload metadata plus future fields; tolerated and discarded per minimal intake architecture | medium |
| `receiveFaceitNotification.response.204` (empty body) | SAD §6 and ADR 0003 durability/duplicate disposition; prior probe 204 wire precedent | medium |
| `receiveFaceitNotification.response.Cache-Control` | SAD §8 privacy and existing no-store error convention | medium |
| `receiveFaceitNotification.response.429.Retry-After` | ADR 0007 source quota and retry guidance | medium |
| `receiveFaceitNotification.error.detail` | CLAUDE.md and existing FastAPI structured detail envelope | medium |
| `receiveFaceitNotification.error.detail.code` | SAD US-01/05/07 validation, admission and durability branches; neutral match namespace | medium |
| `receiveFaceitNotification.error.detail.message` | Safe operational category/action, SAD §8 and spec §6.1 | medium |

Every relevant model column is either directly projected, used to derive the state or grace, or internal to persistence, scheduling, deduplication or channel configuration. Internal columns such as generation, event key, observation start, terminal time, high-water, eligibility flag and verification timestamps are intentionally consumed server-side by the corresponding operation and are documented in [events.md](events.md) / [data-model.md](../data-model.md). There is no unused-in-spec public field and no new schema change from this stage.

## B. Error registry and sequence mapping

The live repository uses `backend/app/channels/errors.py:ERRORS`, a feature-specific registry whose response helper emits `{"detail":{"code":"channel_links.<name>","message":"..."}}`. The matches package has no implemented routes or error registry at this design stage. The following proposed `matches.*` codes form the required new registry contract for implementation. Preserve existing channel-specific mapping and refine shared exception dispatch by route/action, so viewer authorization errors cannot inherit broadcaster-only messages or expose channel configuration details. No existing code is renamed or silently redefined.

| Operation | HTTP | Code | SAD/runtime branch |
|---|---|---|---|
| getChannelRoster | 401 | `matches.invalid_token` | Read authorized current snapshot: absent, expired or invalid signed claims. |
| getChannelRoster | 403 | `matches.access_denied` | Read authorized snapshot / reject untrusted input: role or signed channel mismatch. |
| getChannelRoster | 429 | `matches.roster_rate_limited` | Authorized channel read quota exceeded; no scoped data, backoff. |
| getChannelRoster | 500 | `matches.storage_read_failed` | Loss of consistent authorized EBS snapshot; hide stale display per ADR 0002. |
| getChannelRoster | 503 | `matches.authorization_unavailable` | Shared authorization/read capability unavailable, fail closed per ADR 0006. Missing provider-only capability still returns an unavailable 200 when a safe authorized snapshot is possible. |
| receiveFaceitNotification | 400 | `matches.invalid_notification_json` | Authenticated bounded body cannot be parsed as JSON object; probe precedent. |
| receiveFaceitNotification | 401 | `matches.invalid_webhook_token` | Reject unauthenticated or wrong-source event. |
| receiveFaceitNotification | 413 | `matches.notification_too_large` | Bounded streaming body branch before parsing. |
| receiveFaceitNotification | 422 | `matches.invalid_notification` | Malformed recognized event identity or supplied relevant metadata; reject without verified state mutation. |
| receiveFaceitNotification | 429 | `matches.webhook_rate_limited` | Authenticated valid source admission quota exceeded. |
| receiveFaceitNotification | 503 | `matches.webhook_unavailable` | Missing feature-specific secret/capability, fail closed per ADR 0006. |
| receiveFaceitNotification | 503 | `matches.webhook_storage_unavailable` | Failed or unknown durable receipt/terminal commit, retriable failure. |

HTTP and lifecycle outcomes have separate meanings. Candidate preparation, temporary provider loss, confirmed contradiction and terminal/supersession transitions are 200 read variants. Duplicate, valid ignored and supported terminal events reach 204 without fake conflict errors. Provider 404/429/503, timeouts and mismatched detail identity apply to internal verification and durable retry, not direct viewer HTTP calls. Existing owner mutation cancellations, stale responses, unknown results and 401/403/409 behavior remain governed by the existing channel link contract. A viewer cannot mutate roster state because no roster mutation operation exists. Unsupported method dispatch is ordinary routing behavior outside these two operations. Local hover, tap, close and host highlights are frontend interaction transitions, not endpoints.

## C. Bidirectional coverage

| AC | User story | Operation/response and branch |
|---|---|---|
| AC-01 | US-01 | receiveFaceitNotification 204 accepted and durable verification, getChannelRoster 200 available. |
| AC-01b | US-01 | receiveFaceitNotification 204, candidate retry/exhaustion / later distinct event in events.md; getChannelRoster 200 preparing or temporary hidden / available after valid confirmation. |
| AC-02 | US-01 | getChannelRoster 200 preparing/no_match, readiness does not confirm gameplay. |
| AC-03 | US-02 | getChannelRoster 200 available source-positioned teams; desktop initial closed state is local. |
| AC-03b | US-02 | getChannelRoster 200 complete source order and linked-player highlight; edge panel hover local. |
| AC-03c | US-02 | getChannelRoster 200 same complete roster; mobile selectors and switch local. |
| AC-04 | US-03 | getChannelRoster 200 immediate known snapshot on join/reload/reopen. |
| AC-05 | US-04 | getChannelRoster 200; desktop icon/panel hover and exit local to each viewer. |
| AC-05b | US-04 | getChannelRoster 200; mobile list selection, dismissal, switch and reopening local. |
| AC-06 | US-05 | receiveFaceitNotification 204 terminal disposition or verified terminal details, getChannelRoster 200 hidden when no current eligible selection. |
| AC-07 | US-05 | receiveFaceitNotification 204 duplicate/late disposition, high-water/terminal guarded completion; getChannelRoster 200 current state. |
| AC-07b | US-05 | receiveFaceitNotification 204 candidate, validated strictly newer start in durable selection; getChannelRoster 200 latest match or preserve eligible current roster. |
| AC-08 | US-06 | Existing confirmChannelLink/unlinkChannelLink/getChannelLink reconciliation and getChannelRoster 200 effective new association or hidden state, reset old display. |
| AC-09 | US-07 | getChannelRoster 401/403; existing configuration 401/403 owner restriction; no viewer mutation endpoint. |
| AC-10 | US-07 | receiveFaceitNotification 400/401/413/422, safe rejection and existing verified state retained. 429/503 do not acknowledge accepted disposition. |
| AC-11 | US-07 | receiveFaceitNotification 204 candidate followed by trusted detail validation; getChannelRoster 200 invalid_roster/temporarily_unavailable or available only with complete eligible membership. |
| AC-12 | US-07 | getChannelRoster 200 no_match/preparing/unconfigured vs temporary unavailable, 500/503 read failure hides old roster; desktop host highlight and opened mobile status local. |
| AC-12b | US-07 | getChannelRoster 200 grace or unavailable with no roster, exact original deadline, early invalidation; terminal callback 204 clears matching old roster, recovery only after eligible verification. |
| AC-13 | US-07 | receiveFaceitNotification 204 canonical state updates and getChannelRoster 200 scoped via current link, same team order and own linked player highlight. |

The two operations contain x-sdd-user-stories and x-sdd-acceptance-criteria metadata. Every user story and criterion maps to at least one operation. Both operations read or mutate model entities. The seed runtime diagrams and eight detailed flows were checked against the contract. Async provider verification occurs internally, retries are in events.md, and local viewer controls have no artificial request or status response. No additional authorization or failure branch requires a new upstream sequence because the SAD's existing boundary failure descriptions and accepted ADRs already cover the detailed HTTP status mapping.

## D. Drift checklist

| Check | Result | Evidence |
|---|---|---|
| Endpoint ↔ model (core) | PASS | GET reads current channel link, player selection, membership, canonical state and known hints in a consistent snapshot. POST writes normalized receipts, match/work disposition and optional validated candidate hints under accepted durability rules. |
| Error code ↔ repo definition (core) | PASS — match registry is planned | Existing channels error registry exists and remains compatible. No match-specific error registry or route exists yet. Section B defines all twelve proposed match codes as implementation contracts and verifies the namespace and FastAPI detail convention against the live registry. Reconcile against actual implementation before feature acceptance. |
| Validation ↔ constraint (core) | PASS | Model TEXT identifiers remain opaque, nullable team name and typed state variants follow model/SAD, exact two teams and five players each, explicit source order and 1–60,000 ms grace. Cross-team uniqueness and linked membership are domain checks. The selected 256-character match-ID bound realizes ADR 0003's bounded identity rule without requiring a schema change. |
| OpenAPI ↔ sequence (supporting) | PASS | Accepted/duplicate/ignored/invalid/overloaded/uncertain callback outcomes map to 204/400/401/413/422/429/503. Read normal, hidden/grace and failure branches map to 200/401/403/429/500/503. Lifecycle transition and async branches are explicit in events.md. |
| Back-feed coverage | PASS | 7/7 US, 19/19 AC and both new operations. Existing owner action paths and client-only actions remain tied to their previously specified boundaries. |

There are no unresolved core contract conflicts. The provider-controlled envelope identity is the explicit ADR 0003-specific idempotency design rather than a caller-generated dynamic Idempotency-Key header. The FastAPI detail wrapper follows CLAUDE.md, accepted existing API convention and SAD §8 instead of a standalone root-level errors envelope. The independent webhook API-key security scheme overrides global Twitch bearer authentication per ADR 0006. These conventions are deliberate architectural adaptations of the generic API template.

## E. Validation

- OpenAPI 3.1 checked with cached standalone `openapi-spec-validator` 0.9.0: PASS.
- Parsed actual YAML and validated 41 request, response, header and path examples using JSON Schema Draft 2020-12 with format checking: PASS.
- 26 negative schema checks covered exact team count/order, player count, null/empty identities and nicknames, forbidden extra roster fields, invalid state/grace combinations, bounded match ID, malformed supported events, invalid timestamp/retry_count and error envelope/namespace: PASS.
- Confirmed valid terminal events with missing or unusable hints and valid ignored event are accepted by the request schema.
- Programmatic metadata check against spec §4/§5 confirmed 7/7 US, 19/19 AC, two operations, independent authorization, body limit and required no-store headers. The 204 response has no content.
- Final cross-artifact check verified all six external event types, four normalized internal projections against the data model, twelve planned match error codes, 19 AC coverage rows and local document links. Existing channel API and authorization regression suite: PASS (32 tests).
- No dependencies added to the project and no live backend/hosted credentials used. Contract validation checks the design artifact; match-service implementation, live response mapping, callback delivery and cross-row domain invariants require the planned implementation/acceptance checks.

Next stage: `/sdd:screens match-roster-overlay`.
