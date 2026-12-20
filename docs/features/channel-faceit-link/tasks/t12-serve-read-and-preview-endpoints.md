---
id: T12
title: "Serve authorized configuration read and preview API"
layer: "ports"
deps: ["T11"]
blocks: ["T13"]
acs: ["AC-01","AC-02","AC-02b","AC-03","AC-08","AC-10","AC-16","AC-18"]
files_hint: ["backend/app/channels/__init__.py","backend/app/channels/routes.py","backend/app/channels/errors.py","backend/app/main.py","backend/tests/test_channel_api.py"]
owner: "Backend Lead"
estimate: "8h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T12 — Serve authorized configuration read and preview API

## Place in the sequence

- **Blocked by:** T11 — Wire channel configuration resources and protected service settings.
- **Blocks:** T13 — Serve authorized confirmation and conditional unlink API.
- **Wave:** 7.
- **Lane:** Shared files with T11, T13; serialize edits to overlapping files and follow the dependency order.

## Why (user story)

> **As a** Broadcaster
> **I want** to enter a FACEIT nickname and see the resolved profile
> **So that** I can identify the intended player before linking the channel.
— `spec.md §4, US-01, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
> **I want** to see the current link state whenever I return to the configuration view
> **So that** I can tell which profile is associated with my channel and understand its testing prerequisites.
— `spec.md §4, US-03, verbatim` · full text: [spec.md](../spec.md)

The read and preview HTTP paths provide the initial authorized configuration and search contracts.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> __init__.py                       router registration (existing)
> routes.py                         protected configuration operations
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> | Authorization | Require valid HS256 Twitch extension JWT with signed role `broadcaster`, nonempty string `channel_id`, valid expiration and verified signature using the base64-decoded extension secret. The verified channel ID is the only persistence scope. Reject mismatched explicit channel identifiers, where a contract includes one. Viewer and other roles cannot access protected reads, lookup or mutations. | ADR 0001, spec §6.1 |
— `sad.md §8, Authorization, verbatim` · full text: [sad.md](../sad.md)

> | Error handling | Preserve FastAPI `detail` convention. Distinguish malformed input, confirmed not found, ineligible or changed identity, upstream timeout/unavailability, local/provider quota, unauthorized/forbidden, stale unlink and storage failure. Map malformed or anomalous upstream responses to actionable temporary failure. | CLAUDE.md, spec AC-02 to AC-04b |
— `sad.md §8, Error handling, verbatim` · full text: [sad.md](../sad.md)

> I->>S: Request exact lookup with current authorization token
> alt Authorization denied
> else Per-channel quota exhausted
> else Provider confirms absent profile
> alt CS2 account absent
— `sad.md §6, Flow 1 — Find a FACEIT profile (US-01) selected branches, abridged` · full text: [sad.md](../sad.md)

> I->>S: Request current channel link with latest authorization context
> else Storage read fails
— `sad.md §6, Flow 3 — Load and reconcile saved configuration (US-03) selected branches, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Verify each protected request. The web client uses the current Extension Helper token from `onAuthorized`. The EBS restricts algorithm to HS256, verifies the signature using the base64-decoded extension secret, requires a valid expiry, nonempty opaque `channel_id`, and role `broadcaster`. Backend channel scope comes from that verified claim. A mismatched explicit channel ID is denied. The local automated test suite signs Twitch-shaped fixtures with a distinct test secret and exercises the same verifier. Local interactive fixtures are isolated to the local test environment. Hosted tests use real Twitch tokens.
— `adr/0001-verify-twitch-extension-jwt.md §Decision outcome, ADR 0001, verbatim` · full text: [0001-verify-twitch-extension-jwt.md](../adr/0001-verify-twitch-extension-jwt.md)

> - **Data classification** — Internal. Channel-to-profile associations are configuration data, while selected FACEIT profile display data is public.
— `spec.md §6.1, Data classification, verbatim` · full text: [spec.md](../spec.md)

**Fallback:** if a slice is insufficient or contradicts the code, read its full named artifact and follow it. The upstream artifact is authoritative.

## Data delta

| Column | Type | Constraints | Change |
|---|---|---|---|
| `twitch_channel_id` | TEXT | PRIMARY KEY, NOT NULL | read-only |
| `faceit_player_id` | TEXT | NOT NULL | read-only |
| `faceit_nickname` | TEXT | NOT NULL | read-only |
| `faceit_profile_url` | TEXT | NOT NULL | read-only |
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

Shared responses use `Cache-Control: no-store`. Error shape: `{detail:{code,message,details?}}`; 401 Bearer challenge; 429 Retry-After as defined. No automatic mutation retries.
— `contracts/openapi.yaml §components, BearerAuth, Error and response headers, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

## Acceptance criteria

### AC-01 — happy

> **Given** an authorized Broadcaster opens their channel's configuration
> **When** the Broadcaster searches by a FACEIT nickname, after removing leading and trailing whitespace
> **Then** the system performs an exact FACEIT nickname lookup and displays the resolved profile with the canonical nickname returned by FACEIT, a link to its public profile and its CS2 eligibility, ready for explicit confirmation.
— `spec.md §5, AC-01, verbatim` · full text: [spec.md](../spec.md)

### AC-02 — error

> **Given** a Broadcaster is selecting a profile
> **When** the trimmed nickname is empty, FACEIT rejects its format, or FACEIT confirms that no matching profile exists
> **Then** the system identifies the applicable input or profile-not-found reason, permits correction and leaves the existing link state intact.
— `spec.md §5, AC-02, verbatim` · full text: [spec.md](../spec.md)

### AC-02b — error

> **Given** a Broadcaster searches for a FACEIT profile
> **When** the provider is temporarily unavailable, exceeds the verification timeout, or reports a lookup limit
> **Then** the system explains the applicable temporary failure or lookup restriction, offers retry guidance, and preserves the existing link state. A profile-not-found result is reserved for a confirmed absence.
— `spec.md §5, AC-02b, verbatim` · full text: [spec.md](../spec.md)

### AC-03 — domain invariant

> **Given** a FACEIT profile is found without a linked CS2 account
> **When** the Broadcaster attempts to select it for the channel
> **Then** the system prevents confirmation and explains that the selected FACEIT profile requires a linked CS2 account.
— `spec.md §5, AC-03, verbatim` · full text: [spec.md](../spec.md)

### AC-08 — happy

> **Given** a Broadcaster has successfully saved a channel link
> **When** the Broadcaster returns on another configuration session or after a service restart
> **Then** the configuration displays the saved profile association and the general testing prerequisite for live match tracking.
— `spec.md §5, AC-08, verbatim` · full text: [spec.md](../spec.md)

### AC-10 — error

> **Given** a Broadcaster opens the configuration
> **When** the system cannot load the current channel link state
> **Then** the configuration explains that loading failed and provides a way to retry. It reserves the unconfigured state for a channel whose association has been successfully checked.
— `spec.md §5, AC-10, verbatim` · full text: [spec.md](../spec.md)

### AC-16 — authorization

> **Given** a Broadcaster is authenticated for one Twitch channel
> **When** that Broadcaster attempts to search profiles for, access or change another channel's private configuration
> **Then** the system denies the action, protects the other channel's configuration, and leaves both associations unchanged.
— `spec.md §5, AC-16, verbatim` · full text: [spec.md](../spec.md)

### AC-18 — authorization

> **Given** a Viewer or another actor lacks the channel owner's configuration authority
> **When** that actor attempts to search for a profile in the channel configuration, read private configuration, create, change or unlink the channel's profile association
> **Then** the system denies the action and leaves the broadcaster's configuration unchanged.
— `spec.md §5, AC-18, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Mount the existing channels router under API v1 without changing `/health`; expose protected GET state and POST preview routes with request/response DTOs matching OpenAPI.
- [ ] Verify owner and signed path scope on each action before calling services; normalize validation/authorization/provider/storage errors into the structured `detail` envelope and correct status. Apply `Cache-Control: no-store` on protected responses, WWW-Authenticate for 401 and Retry-After on throttling when available.
- [ ] Test the normal API entry via FastAPI TestClient with controlled JWT/provider/store fixtures: linked/empty/error reads, eligible/ineligible preview, malformed/empty/absent input, quota and upstream failures, missing/wrong-scope token and viewer denial.

## Edge cases

| Case | Behaviour |
|---|---|
| Valid viewer/wrong signed channel | 403, no internal data, provider or quota access. |
| Invalid token | 401 with Bearer challenge. |
| Provider unavailable vs absent | Correct 5xx vs 404; preserve distinct codes. |
| GET store read failure | 500 load error, never return link null. |

## Definition of Done

- [ ] GET/POST contract entry-point tests pass for success, error envelope/status/headers, owner authorization, channel isolation and read/preview semantics.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
