---
id: T19
title: "Exercise backend authorization, concurrency and persistence acceptance"
layer: "tests"
deps: ["T13"]
blocks: ["T20"]
acs: ["AC-08","AC-13","AC-14b","AC-16","AC-17","AC-18","AC-02b"]
files_hint: ["backend/tests/test_channel_acceptance.py","backend/tests/test_channel_performance.py"]
owner: "QA Lead"
estimate: "8h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T19 — Exercise backend authorization, concurrency and persistence acceptance

## Place in the sequence

- **Blocked by:** T13 — Serve authorized confirmation and conditional unlink API.
- **Blocks:** T20 — Verify full configuration journey and record acceptance evidence.
- **Wave:** 9.
- **Lane:** Own lane; can run in parallel with independent tasks.

## Why (user story)

> **As a** Broadcaster
> **I want** the extension to protect my channel's configuration from changes originating in other channels or from viewers
> **So that** my selected FACEIT profile remains under my control.
— `spec.md §4, US-06, verbatim` · full text: [spec.md](../spec.md)

> **As a** Viewer
> **I want** my interaction with an extension in a Twitch channel to leave the channel link unchanged
> **So that** the broadcaster's configuration stays consistent for everyone watching that channel.
— `spec.md §4, US-07, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
> **I want** to select and confirm a different FACEIT profile
> **So that** my channel can follow the intended player after a correction or change.
— `spec.md §4, US-04, verbatim` · full text: [spec.md](../spec.md)

The integrated backend checks demonstrate authorization, persistence and concurrency targets against controlled dependencies.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> The EBS is the only process that accesses SQLite and the FACEIT API. The configuration view is a browser client, and its saved-link display is obtained from the EBS. The existing probes remain development evidence. Future match lookup logic can consume the stable Player ID through the channels module's read interface.
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> | Configuration load and save latency | p95 ≤ 500 ms per operation, excluding the external FACEIT verification interval | Measure load, save, replacement and unlink separately during the ten-channel concurrent test |
> | FACEIT verification timeout | ≤ 10 s | Simulated delayed and unavailable provider responses, measuring time to a terminal success or actionable error |
> | Concurrent configuration | ≥ 10 concurrent channel operations in the local test environment | Parallel configuration exercise across ten independent test channels; check latency and association isolation |
> | Association integrity | 100% of successful saves survive service restart, with one effective link per channel | Persistence, duplicate confirmation, concurrent selection and restart tests |
> | Failure preservation | 100% of confirmed failed or canceled replacements and unlinks leave the saved association unchanged by the unsuccessful action | Exercise lookup, save, authorization and cancellation failures, including independent successful changes from other sessions and state reconciliation after an unknown response |
— `spec.md §6, Configuration load and save latency, FACEIT verification timeout, Concurrent configuration, Association integrity, Failure preservation, verbatim` · full text: [spec.md](../spec.md)

> - **Security review** — Required, because the feature introduces a channel-owner authorization and isolation boundary.
— `spec.md §6.1, Security review, verbatim` · full text: [spec.md](../spec.md)

> | Hosted authorization integration differs from the local fixture | High | Verify real Twitch Extension Helper tokens for owner and viewer in Twitch hosted testing before feature acceptance. Architecture source and shared verifier selected in ADR 0001. | Tech Lead |
> | SQLite concurrent writes or persistent-disk failure | Medium | Exercise concurrent saves and restart using real temporary-file SQLite. Review backups and durable volume before hosted testing and revisit SQLite if measurements fail or scaling topology changes. | Tech Lead |
> | Provider outage, unexpected schema or throttling | Medium | Enforce the deadline, validate responses, expose actionable errors and exercise fault scenarios before feature acceptance. | Tech Lead |
> | A signed preview can be copied and replayed until expiry by the same authorized channel | Medium | Prevent normal UI reuse through selection invalidation, bind proof to channel and exact Player ID, revalidate each use and cover token abuse and leakage during security review before feature acceptance. | Security Lead |
— `sad.md §11, Hosted authorization integration, SQLite concurrent writes, Provider outage, A signed preview, verbatim` · full text: [sad.md](../sad.md)

> S-->>IA: Deny cross-channel action without private state
> S->>D: Upsert shared Player ID under channel A key
> S->>D: Upsert shared Player ID under channel B key
> D-->>S: Return unchanged shared Player ID for channel B
— `sad.md §6, Flow 6 — Keep channel configuration isolated (US-06) selected branches, abridged` · full text: [sad.md](../sad.md)

**Fallback:** if a slice is insufficient or contradicts the code, read its full named artifact and follow it. The upstream artifact is authoritative.

## Data delta

| Column | Type | Constraints | Change |
|---|---|---|---|
| `twitch_channel_id` | TEXT | PRIMARY KEY, NOT NULL | verify read/write |
| `faceit_player_id` | TEXT | NOT NULL | verify read/write |
| `faceit_nickname` | TEXT | NOT NULL | verify read/write |
| `faceit_profile_url` | TEXT | NOT NULL | verify read/write |
— `data-model.md §Entities, channel_links table, abridged` · full text: [data-model.md](../data-model.md)

> | Primary key index (automatically managed by SQLite) | `twitch_channel_id` | Flow 3 read/reconciliation, Flows 2 and 4 channel-keyed upsert, Flows 5 and 6 conditional delete and current-row read; AC-07–AC-09, AC-10b, AC-13–AC-14b, AC-17. |
> A channel-key lookup already identifies at most one row, so the expected Player ID predicate in unlink is applied to that record. The detailed flows contain no current query by FACEIT Player ID alone. No additional index or FK index is required for this increment. Reassess indexes when the match feature defines its own access patterns.
— `data-model.md §Indexes, channel-key access, verbatim` · full text: [data-model.md](../data-model.md)

No additional schema changes.

## API contract

- `POST /api/v1/channels/{channel_id}/faceit-link/preview` → 200 ProfilePreview. Request: path `channel_id`; BearerAuth; JSON `nickname`.
- Response: `ProfilePreview`: `profile` (`faceit_player_id`, `faceit_nickname`, `faceit_profile_url`), `cs2_eligible`; eligible adds `preview_proof`, `preview_expires_at`, ineligible has neither.
- Errors: 400 channel_links.invalid_nickname · 401 channel_links.invalid_token · 403 channel_links.access_denied · 404 channel_links.profile_not_found · 422 channel_links.invalid_request · 429 channel_links.rate_limit_exceeded/channel_links.provider_rate_limited · 502 channel_links.provider_invalid_response · 503 channel_links.provider_unavailable · 504 channel_links.provider_timeout.
— `contracts/openapi.yaml §paths, operationId previewFaceitProfile, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

- `GET /api/v1/channels/{channel_id}/faceit-link` → 200 LinkState. Request: path `channel_id`; BearerAuth.
- Response: `LinkState`: `link` is `ChannelLink` (`twitch_channel_id`, `faceit_player_id`, `faceit_nickname`, `faceit_profile_url`) or null (confirmed absence).
- Errors: 401 channel_links.invalid_token · 403 channel_links.access_denied · 500 channel_links.storage_read_failed.
— `contracts/openapi.yaml §paths, operationId getChannelLink, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

- `PUT /api/v1/channels/{channel_id}/faceit-link` → 200 LinkedState. Request: path `channel_id`; BearerAuth; JSON `faceit_player_id`, `preview_proof`.
- Response: `LinkedState`: non-null `link` with all four `ChannelLink` fields, committed.
- Errors: 400 channel_links.invalid_preview · 401 channel_links.invalid_token · 403 channel_links.access_denied · 404 channel_links.profile_not_found · 409 channel_links.preview_expired/channel_links.cs2_required · 422 channel_links.invalid_request · 429 channel_links.rate_limit_exceeded/channel_links.provider_rate_limited · 500 channel_links.storage_write_failed · 502 channel_links.provider_invalid_response/channel_links.player_id_mismatch · 503 channel_links.provider_unavailable · 504 channel_links.provider_timeout.
— `contracts/openapi.yaml §paths, operationId confirmChannelLink, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

- `DELETE /api/v1/channels/{channel_id}/faceit-link` → 200 UnconfiguredState. Request: path `channel_id`; BearerAuth; query `expected_player_id`.
- Response: `UnconfiguredState`: `link: null`; 409 `detail.details.current_link` includes all four `ChannelLink` fields.
- Errors: 401 channel_links.invalid_token · 403 channel_links.access_denied · 409 channel_links.stale_unlink · 422 channel_links.invalid_request · 500 channel_links.storage_write_failed.
— `contracts/openapi.yaml §paths, operationId unlinkChannelLink, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

Shared responses use `Cache-Control: no-store`. Error shape: `{detail:{code,message,details?}}`; 401 Bearer challenge; 429 Retry-After as defined. No automatic mutation retries.
— `contracts/openapi.yaml §components, BearerAuth, Error and response headers, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

## Acceptance criteria

### AC-08 — happy

> **Given** a Broadcaster has successfully saved a channel link
> **When** the Broadcaster returns on another configuration session or after a service restart
> **Then** the configuration displays the saved profile association and the general testing prerequisite for live match tracking.
— `spec.md §5, AC-08, verbatim` · full text: [spec.md](../spec.md)

### AC-13 — domain invariant

> **Given** a Broadcaster configures the same channel from two sessions
> **When** both sessions successfully confirm different eligible profiles concurrently
> **Then** the channel retains exactly one complete link, and reopening configuration displays the association from the successful save recorded last.
— `spec.md §5, AC-13, verbatim` · full text: [spec.md](../spec.md)

### AC-14b — domain invariant

> **Given** a Broadcaster is confirming removal of a specific linked FACEIT Player ID and another configuration session has since saved a different profile for the channel
> **When** the Broadcaster confirms the removal of the former profile
> **Then** the newer association remains effective, the current profile is displayed, and removal requires a new confirmation for that profile.
— `spec.md §5, AC-14b, verbatim` · full text: [spec.md](../spec.md)

### AC-16 — authorization

> **Given** a Broadcaster is authenticated for one Twitch channel
> **When** that Broadcaster attempts to search profiles for, access or change another channel's private configuration
> **Then** the system denies the action, protects the other channel's configuration, and leaves both associations unchanged.
— `spec.md §5, AC-16, verbatim` · full text: [spec.md](../spec.md)

### AC-17 — domain invariant

> **Given** two authorized Broadcasters independently link the same FACEIT Player ID to their respective channels
> **When** one Broadcaster replaces or unlinks their profile
> **Then** the other channel's association remains intact.
— `spec.md §5, AC-17, verbatim` · full text: [spec.md](../spec.md)

### AC-18 — authorization

> **Given** a Viewer or another actor lacks the channel owner's configuration authority
> **When** that actor attempts to search for a profile in the channel configuration, read private configuration, create, change or unlink the channel's profile association
> **Then** the system denies the action and leaves the broadcaster's configuration unchanged.
— `spec.md §5, AC-18, verbatim` · full text: [spec.md](../spec.md)

### AC-02b — error

> **Given** a Broadcaster searches for a FACEIT profile
> **When** the provider is temporarily unavailable, exceeds the verification timeout, or reports a lookup limit
> **Then** the system explains the applicable temporary failure or lookup restriction, offers retry guidance, and preserves the existing link state. A profile-not-found result is reserved for a confirmed absence.
— `spec.md §5, AC-02b, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Exercise all four normal EBS endpoints with signed independent local fixtures, real migrated temporary SQLite and controlled provider behavior. Test authorize/deny matrix across roles and channels, including preview-proof tampering, expiry, wrong scope, retained proof revalidation and no secret exposure.
- [ ] Run ten independent concurrent channel operations; measure load, save, replacement and unlink p95 separately with provider duration excluded, and separately test total verification deadline with delayed/unavailable provider. Record measured results; if any threshold fails, fix in responsible task before accepting the feature.
- [ ] Verify durable state after service restart, duplicate/same-ID and concurrent successful commits, stale unlink and independent same-player links. Check confirmed failures make no mutation and denied actions cause no provider/quota/database mutations.
- [ ] Run backend regression, migration and lint checks; record findings for the required feature security review and hosted authorization exercise.

## Edge cases

| Case | Behaviour |
|---|---|
| Cross-channel and viewer direct requests | Deny all protected methods before reading private data or consuming quota. |
| Ten-channel parallel test | Isolation maintained; operation-specific p95 and provider timeout checked against exact spec numbers. |
| Provider timeout or throttling | Preserve existing state and meaningful actionable error. |
| Last successful concurrent commit and stale unlink | Single complete record, correct current identity. |

## Definition of Done

- [ ] Backend acceptance and performance tests pass with measured spec targets, signed negative auth cases, persistence/concurrency and no state changes from denied/failed actions.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
