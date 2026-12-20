---
id: T8
title: "Orchestrate nickname lookup and eligible preview issuance"
layer: "app"
deps: ["T5","T6","T7"]
blocks: ["T9"]
acs: ["AC-01","AC-02","AC-02b","AC-03","AC-06b"]
files_hint: ["backend/app/channels/service.py","backend/tests/test_channel_service.py"]
owner: "Backend Lead"
estimate: "5h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T8 — Orchestrate nickname lookup and eligible preview issuance

## Place in the sequence

- **Blocked by:** T5 — Issue and verify expiring channel-bound profile proofs, T6 — Implement bounded async FACEIT profile verification, T7 — Enforce rolling per-channel verification allowance.
- **Blocks:** T9 — Revalidate selected identity and commit channel association.
- **Wave:** 3.
- **Lane:** Shared files with T9, T10; serialize edits to overlapping files and follow the dependency order.

## Why (user story)

> **As a** Broadcaster
> **I want** to enter a FACEIT nickname and see the resolved profile
> **So that** I can identify the intended player before linking the channel.
— `spec.md §4, US-01, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
> **I want** to explicitly confirm the resolved FACEIT profile
> **So that** my Twitch channel has a saved player association for future match tracking.
— `spec.md §4, US-02, verbatim` · full text: [spec.md](../spec.md)

The preview use case produces an eligible or ineligible candidate without modifying the saved association.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> service.py                        selection, verification and mutation orchestration
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> - Malformed or unresolvable nickname — validate the selection and explain correction without changing the saved association.
— `spec.md §6.1, Malformed or unresolvable nickname, verbatim` · full text: [spec.md](../spec.md)

> I->>I: Trim outer whitespace and invalidate previous selection
> S->>S: Verify owner and channel scope and validate input
> S->>S: Atomically check and reserve quota only for authorized valid input
> S-->>I: Return ineligible profile preview
> S->>S: Sign channel-bound selection proof with expiry
> S-->>I: Return eligible preview and proof
— `sad.md §6, Flow 1 — Find a FACEIT profile (US-01) selected branches, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Signed expiring proof, valid for ten minutes. Use a separate server-only signing secret and explicit token purpose, with signature, expiry, verified channel scope and selected Player ID. The browser retains only the current proof in memory, clears it on nickname edits, new searches, cancellation or expiry, and ignores superseded lookup responses. The EBS verifies the proof before contacting FACEIT by Player ID and checks identity and CS2 eligibility again. Only successful revalidation produces a durable link.
— `adr/0003-sign-expiring-profile-previews.md §Decision outcome, ADR 0003, verbatim` · full text: [0003-sign-expiring-profile-previews.md](../adr/0003-sign-expiring-profile-previews.md)

> **Chosen:** In-process rolling window of ten external verification requests per channel per minute. Count nickname lookups and confirmation-time revalidation, including attempts that encounter upstream errors. Validate authorization and local input or proof before the atomic quota reservation; requests rejected by the quota never contact FACEIT. Use monotonic time, synchronize reservation, expire stale entries and communicate remaining wait when limited. Preserve the provider's valid retry guidance on upstream throttling. The Project owner confirmed the local MVP quota at API review. Provider quota adequacy at production scale and aggregate production rate remain tracked in SAD §11.
— `adr/0005-limit-verification-per-channel-in-memory.md §Decision outcome, ADR 0005, verbatim` · full text: [0005-limit-verification-per-channel-in-memory.md](../adr/0005-limit-verification-per-channel-in-memory.md)

**Fallback:** if a slice is insufficient or contradicts the code, read its full named artifact and follow it. The upstream artifact is authoritative.

## Data delta

No DB changes.

## API contract

- `POST /api/v1/channels/{channel_id}/faceit-link/preview` → 200 ProfilePreview. Request: path `channel_id`; BearerAuth; JSON `nickname`.
- Response: `ProfilePreview`: `profile` (`faceit_player_id`, `faceit_nickname`, `faceit_profile_url`), `cs2_eligible`; eligible adds `preview_proof`, `preview_expires_at`, ineligible has neither.
- Errors: 400 channel_links.invalid_nickname · 401 channel_links.invalid_token · 403 channel_links.access_denied · 404 channel_links.profile_not_found · 422 channel_links.invalid_request · 429 channel_links.rate_limit_exceeded/channel_links.provider_rate_limited · 502 channel_links.provider_invalid_response · 503 channel_links.provider_unavailable · 504 channel_links.provider_timeout.
— `contracts/openapi.yaml §paths, operationId previewFaceitProfile, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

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

### AC-06b — domain invariant

> **Given** a Broadcaster has a successful profile preview
> **When** the Broadcaster changes the nickname input, starts a new search, cancels the selection, or its confirmation proof expires
> **Then** the configuration UI invalidates the previous preview and requires a new successful lookup before the player can be confirmed. The saved link remains effective. The server verifies a signed, channel-bound preview proof and revalidates the exact Player ID and CS2 eligibility on every confirmation. A proof retained outside the normal UI by the authorized owner can be reused within its ten-minute validity.
— `spec.md §5, AC-06b, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Create preview use case in `channels/service.py` accepting verified channel scope supplied by the authorization boundary. Trim nickname and reject empty input before quota reservation.
- [ ] Atomically reserve local allowance; call FACEIT adapter using exact nickname and map typed upstream results. Return canonical public fields and CS2 eligibility, with signed proof plus expiration only for eligible profile.
- [ ] Keep this flow free of repository mutation and provider enrollment; test orchestration and failure categories with injected adapter/quota/selection dependencies.

## Edge cases

| Case | Behaviour |
|---|---|
| Empty trimmed nickname | Reject before reservation or provider access. |
| Provider confirms absent or rejects nickname | Return distinct actionable category. |
| Ineligible profile | Return preview without proof or confirmable selection. |
| Temporary failure or quota denial | No persistence mutation; expose applicable retry reason. |

## Definition of Done

- [ ] Preview use-case tests pass for trimmed exact lookup, eligible proof issuance, ineligible preview, error categories and no database mutation.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
