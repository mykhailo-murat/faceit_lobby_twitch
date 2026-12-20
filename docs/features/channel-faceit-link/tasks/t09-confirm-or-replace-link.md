---
id: T9
title: "Revalidate selected identity and commit channel association"
layer: "app"
deps: ["T2","T8"]
blocks: ["T10"]
acs: ["AC-04","AC-04b","AC-05","AC-06","AC-07","AC-11","AC-12"]
files_hint: ["backend/app/channels/service.py","backend/tests/test_channel_service.py"]
owner: "Backend Lead"
estimate: "7h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T9 — Revalidate selected identity and commit channel association

## Place in the sequence

- **Blocked by:** T2 — Map the channel-link entity and persist atomic upserts, T8 — Orchestrate nickname lookup and eligible preview issuance.
- **Blocks:** T10 — Expose channel-scoped read and conditional unlink use cases.
- **Wave:** 4.
- **Lane:** Shared files with T8, T10; serialize edits to overlapping files and follow the dependency order.

## Why (user story)

> **As a** Broadcaster
> **I want** to explicitly confirm the resolved FACEIT profile
> **So that** my Twitch channel has a saved player association for future match tracking.
— `spec.md §4, US-02, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
> **I want** to select and confirm a different FACEIT profile
> **So that** my channel can follow the intended player after a correction or change.
— `spec.md §4, US-04, verbatim` · full text: [spec.md](../spec.md)

The confirmation use case validates selection and provider identity before replacing the durable channel state.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> service.py                        selection, verification and mutation orchestration
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> | Failure preservation | 100% of confirmed failed or canceled replacements and unlinks leave the saved association unchanged by the unsuccessful action | Exercise lookup, save, authorization and cancellation failures, including independent successful changes from other sessions and state reconciliation after an unknown response |
— `spec.md §6, Failure preservation, verbatim` · full text: [spec.md](../spec.md)

> S->>S: Verify owner, channel scope, proof signature, purpose, expiry and Player ID
> S->>X: Fetch exact selected Player ID within verification deadline
> S->>D: Atomically upsert channel link by verified channel ID
> alt Commit confirmed
> else Confirmed storage failure
— `sad.md §6, Flow 2 — Confirm a channel link (US-02) selected branches, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Single current row. Store the opaque Twitch channel ID, stable FACEIT Player ID and last confirmed canonical display information. Use an atomic SQLite-backed upsert keyed by channel ID and a conditional unlink keyed by channel ID and the explicitly confirmed Player ID. Read a different current association on a stale removal. Return success only after commit. A missing row represents a successfully checked unconfigured channel. A same-ID reconfirmation refreshes saved display data without creating a second link.
— `adr/0002-store-one-current-link-per-channel.md §Decision outcome, ADR 0002, verbatim` · full text: [0002-store-one-current-link-per-channel.md](../adr/0002-store-one-current-link-per-channel.md)

> **Chosen:** Signed expiring proof, valid for ten minutes. Use a separate server-only signing secret and explicit token purpose, with signature, expiry, verified channel scope and selected Player ID. The browser retains only the current proof in memory, clears it on nickname edits, new searches, cancellation or expiry, and ignores superseded lookup responses. The EBS verifies the proof before contacting FACEIT by Player ID and checks identity and CS2 eligibility again. Only successful revalidation produces a durable link.
— `adr/0003-sign-expiring-profile-previews.md §Decision outcome, ADR 0003, verbatim` · full text: [0003-sign-expiring-profile-previews.md](../adr/0003-sign-expiring-profile-previews.md)

> **Chosen:** Asynchronous provider adapter. Add a lifespan-managed async HTTP client (HTTPX) under the existing FACEIT integration boundary. Wrap the complete awaited verification request, response consumption and validation in an overall ten-second deadline, with appropriately bounded transport timeouts, bounded response size and no automatic provider retries. Use the Data API exact nickname lookup and lookup by Player ID. Validate response identity, public link and CS2 game information, distinguishing confirmed absence, rejected nickname, temporary errors and throttling. Execute short SQLite repository calls in a worker thread with sessions created and closed there, after verification. The detailed dependency pin and adapter interfaces follow during implementation planning.
— `adr/0004-bound-asynchronous-faceit-verification.md §Decision outcome, ADR 0004, verbatim` · full text: [0004-bound-asynchronous-faceit-verification.md](../adr/0004-bound-asynchronous-faceit-verification.md)

> | Enrollment | Show the same general test-phase prerequisite for all links. Enrollment status, management and match-event state are outside the configuration contract. | Spec AC-05 |
— `sad.md §8, Enrollment, verbatim` · full text: [sad.md](../sad.md)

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

### AC-05 — cross-context

> **Given** a resolved profile is eligible, regardless of whether match-event enrollment has been arranged
> **When** the Broadcaster confirms the profile during the test phase
> **Then** the system saves the channel link and displays a general explanation of the manual match-event enrollment prerequisite for live tracking. The explanation is identical for all profiles during the test phase.
— `spec.md §5, AC-05, verbatim` · full text: [spec.md](../spec.md)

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

### AC-12 — error

> **Given** a Broadcaster has a saved channel link
> **When** the new profile lookup fails, confirmation is canceled, or the replacement is confirmed to have failed
> **Then** the unsuccessful operation leaves the saved association intact. Independent successful changes from other sessions remain effective. For a confirmed failure, the system explains the reason and provides a way to retry.
— `spec.md §5, AC-12, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Implement confirmation accepting verified channel scope, selected Player ID and signed proof. Verify proof before quota admission; revalidate exact Player ID/CS2 through async adapter before touching the repository.
- [ ] Offload synchronous repository operation from event loop to worker thread with per-call session lifetime. Reuse atomic upsert for initial link, same-ID refresh and replacement; return committed public metadata only after commit.
- [ ] Map confirmed failure without mutation and leave unknown transport outcome to clients' read flow. Instrument provider interval separately from local save/replace durations without logging secrets.
- [ ] Test invalid and expired proof, quota/provider failures, changed identity/no CS2, same-ID refresh, different-ID replacement and committed/not-committed outcomes.

## Edge cases

| Case | Behaviour |
|---|---|
| Invalid, expired or wrong-channel proof | No quota or persistence access. |
| Provider rejects revalidation or loses CS2 eligibility | No write, actionable distinct failure. |
| Confirmed database failure | Do not report success; failed operation makes no mutation. |
| Eligible but enrollment not arranged | Save the link; no provider enrollment call. |

## Definition of Done

- [ ] Confirmation use-case tests pass for exact-ID revalidation, atomic save/replacement/reconfirmation, and all proof/provider/commit failures leaving the saved state intact.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
