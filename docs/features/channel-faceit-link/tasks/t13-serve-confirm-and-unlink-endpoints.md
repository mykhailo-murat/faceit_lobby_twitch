---
id: T13
title: "Serve authorized confirmation and conditional unlink API"
layer: "ports"
deps: ["T12"]
blocks: ["T19"]
acs: ["AC-04","AC-04b","AC-06","AC-07","AC-11","AC-14","AC-14b","AC-15"]
files_hint: ["backend/app/channels/routes.py","backend/app/channels/errors.py","backend/tests/test_channel_api.py"]
owner: "Backend Lead"
estimate: "7h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T13 — Serve authorized confirmation and conditional unlink API

## Place in the sequence

- **Blocked by:** T12 — Serve authorized configuration read and preview API.
- **Blocks:** T19 — Exercise backend authorization, concurrency and persistence acceptance.
- **Wave:** 8.
- **Lane:** Shared files with T12; serialize edits to overlapping files and follow the dependency order.

## Why (user story)

> **As a** Broadcaster
> **I want** to explicitly confirm the resolved FACEIT profile
> **So that** my Twitch channel has a saved player association for future match tracking.
— `spec.md §4, US-02, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
> **I want** to remove the saved link from my channel
> **So that** the channel stops being associated with that player until I configure another profile.
— `spec.md §4, US-05, verbatim` · full text: [spec.md](../spec.md)

The mutation HTTP paths expose confirmed save and unlink outcomes, including conditional stale removal.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> __init__.py                       router registration (existing)
> routes.py                         protected configuration operations
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> | Failure preservation | 100% of confirmed failed or canceled replacements and unlinks leave the saved association unchanged by the unsuccessful action | Exercise lookup, save, authorization and cancellation failures, including independent successful changes from other sessions and state reconciliation after an unknown response |
— `spec.md §6, Failure preservation, verbatim` · full text: [spec.md](../spec.md)

> | Error handling | Preserve FastAPI `detail` convention. Distinguish malformed input, confirmed not found, ineligible or changed identity, upstream timeout/unavailability, local/provider quota, unauthorized/forbidden, stale unlink and storage failure. Map malformed or anomalous upstream responses to actionable temporary failure. | CLAUDE.md, spec AC-02 to AC-04b |
— `sad.md §8, Error handling, verbatim` · full text: [sad.md](../sad.md)

> I->>S: Confirm selected Player ID with proof and current authorization
> alt Invalid owner or selection proof
> alt Commit confirmed
> else Response lost or ambiguous
— `sad.md §6, Flow 2 — Confirm a channel link (US-02) selected branches, abridged` · full text: [sad.md](../sad.md)

> S->>D: Conditionally delete by channel ID and confirmed Player ID
> alt Current profile differs
> else Confirmed transaction failure
— `sad.md §6, Flow 5 — Unlink a FACEIT profile (US-05) selected branches, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Verify each protected request. The web client uses the current Extension Helper token from `onAuthorized`. The EBS restricts algorithm to HS256, verifies the signature using the base64-decoded extension secret, requires a valid expiry, nonempty opaque `channel_id`, and role `broadcaster`. Backend channel scope comes from that verified claim. A mismatched explicit channel ID is denied. The local automated test suite signs Twitch-shaped fixtures with a distinct test secret and exercises the same verifier. Local interactive fixtures are isolated to the local test environment. Hosted tests use real Twitch tokens.
— `adr/0001-verify-twitch-extension-jwt.md §Decision outcome, ADR 0001, verbatim` · full text: [0001-verify-twitch-extension-jwt.md](../adr/0001-verify-twitch-extension-jwt.md)

> **Chosen:** Single current row. Store the opaque Twitch channel ID, stable FACEIT Player ID and last confirmed canonical display information. Use an atomic SQLite-backed upsert keyed by channel ID and a conditional unlink keyed by channel ID and the explicitly confirmed Player ID. Read a different current association on a stale removal. Return success only after commit. A missing row represents a successfully checked unconfigured channel. A same-ID reconfirmation refreshes saved display data without creating a second link.
— `adr/0002-store-one-current-link-per-channel.md §Decision outcome, ADR 0002, verbatim` · full text: [0002-store-one-current-link-per-channel.md](../adr/0002-store-one-current-link-per-channel.md)

**Fallback:** if a slice is insufficient or contradicts the code, read its full named artifact and follow it. The upstream artifact is authoritative.

## Data delta

| Column | Type | Constraints | Change |
|---|---|---|---|
| `twitch_channel_id` | TEXT | PRIMARY KEY, NOT NULL | existing table, scoped operation |
| `faceit_player_id` | TEXT | NOT NULL | existing table, scoped operation |
| `faceit_nickname` | TEXT | NOT NULL | existing table, scoped operation |
| `faceit_profile_url` | TEXT | NOT NULL | existing table, scoped operation |
— `data-model.md §Entities, channel_links table, abridged` · full text: [data-model.md](../data-model.md)

> | Primary key index (automatically managed by SQLite) | `twitch_channel_id` | Flow 3 read/reconciliation, Flows 2 and 4 channel-keyed upsert, Flows 5 and 6 conditional delete and current-row read; AC-07–AC-09, AC-10b, AC-13–AC-14b, AC-17. |
> A channel-key lookup already identifies at most one row, so the expected Player ID predicate in unlink is applied to that record. The detailed flows contain no current query by FACEIT Player ID alone. No additional index or FK index is required for this increment. Reassess indexes when the match feature defines its own access patterns.
— `data-model.md §Indexes, channel-key access, verbatim` · full text: [data-model.md](../data-model.md)

No additional schema changes.

## API contract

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

### AC-04 — happy

> **Given** an authorized Broadcaster has selected a resolved and eligible FACEIT profile
> **When** the Broadcaster explicitly confirms the current verified profile selection
> **Then** the system revalidates that exact FACEIT Player ID and its CS2 eligibility and, on successful verification, saves the channel link and confirms success after the association is durably saved.
— `spec.md §5, AC-04, verbatim` · full text: [spec.md](../spec.md)

### AC-04b — error

> **Given** a Broadcaster confirms a previously eligible profile selection
> **When** the confirmation-time check cannot verify the same FACEIT Player ID or its CS2 eligibility
> **Then** the system blocks the save, identifies the applicable reason, provides a correction or retry path, and retains the existing link state.
— `spec.md §5, AC-04b, verbatim` · full text: [spec.md](../spec.md)

### AC-06 — domain invariant

> **Given** a Broadcaster has yet to confirm an eligible profile selection
> **When** the Broadcaster attempts to establish a channel link
> **Then** the system requires the resolved profile to be confirmed first and retains the current link state.
— `spec.md §5, AC-06, verbatim` · full text: [spec.md](../spec.md)

### AC-07 — domain invariant

> **Given** a channel already links to the selected FACEIT Player ID
> **When** the Broadcaster confirms that same profile again
> **Then** the channel retains exactly one effective association, refreshes its saved profile display information using the successful confirmation, and confirms the operation without creating a duplicate.
— `spec.md §5, AC-07, verbatim` · full text: [spec.md](../spec.md)

### AC-11 — happy

> **Given** a Broadcaster has an existing channel link and selects another eligible FACEIT profile
> **When** the Broadcaster confirms the replacement
> **Then** the new profile becomes the channel's sole effective association and future match lookups use that player identity.
— `spec.md §5, AC-11, verbatim` · full text: [spec.md](../spec.md)

### AC-14 — happy

> **Given** a Broadcaster has a saved channel link
> **When** the Broadcaster confirms that the profile should be unlinked
> **Then** the channel becomes unconfigured, subsequent match lookups have no selected profile, and the unconfigured state persists after restart.
— `spec.md §5, AC-14, verbatim` · full text: [spec.md](../spec.md)

### AC-14b — domain invariant

> **Given** a Broadcaster is confirming removal of a specific linked FACEIT Player ID and another configuration session has since saved a different profile for the channel
> **When** the Broadcaster confirms the removal of the former profile
> **Then** the newer association remains effective, the current profile is displayed, and removal requires a new confirmation for that profile.
— `spec.md §5, AC-14b, verbatim` · full text: [spec.md](../spec.md)

### AC-15 — error

> **Given** a Broadcaster has a saved channel link
> **When** the Broadcaster cancels the unlink action or the operation is confirmed to have failed
> **Then** the canceled or unsuccessful action leaves the saved association intact, with a clear retry option for a confirmed failure that is not a stale removal. Independent successful changes from other sessions remain effective.
— `spec.md §5, AC-15, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Add PUT explicit confirmation and DELETE expected_player_id routes using the same verified owner dependency and structured error mapping. Enforce required body/query fields, strict shape and proof input.
- [ ] Return PUT committed LinkedState, DELETE committed UnconfiguredState, and stale unlink 409 with `detail.details.current_link`. Use correct 400/401/403/404/409/422/429/500/502/503/504 distinctions where specified. Report storage_write_failed only when the mutation is confirmed unsuccessful; do not invent a definitive state for ambiguous outcome.
- [ ] Extend API integration tests for first link/reconfirmation/replacement, invalid/expired proof, failed revalidation, current/absent/stale unlink, confirmed write failure, wrong role/channel and malformed inputs with response headers.

## Edge cases

| Case | Behaviour |
|---|---|
| Wrong-scope proof or Player ID | Reject before provider reservation. |
| CS2 lost or proof expired | 409 selection conflict with applicable code. |
| Stale unlink | 409 returns current profile, preserved. |
| Response lost after commit | Do not automatically retry; consumer reads state. |

## Definition of Done

- [ ] PUT/DELETE normal entry-point tests pass for all contracted outcomes, stale protection, same-ID refresh, confirmed failure and authorization boundary.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
