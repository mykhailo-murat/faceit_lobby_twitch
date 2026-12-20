---
id: T4
title: "Verify Twitch extension owner JWT and derive channel scope"
layer: "ports"
deps: []
blocks: ["T5","T6"]
acs: ["AC-16","AC-18"]
files_hint: ["backend/app/channels/authorization.py","backend/pyproject.toml","backend/uv.lock","backend/tests/test_channel_authorization.py"]
owner: "Backend Lead"
estimate: "6h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T4 — Verify Twitch extension owner JWT and derive channel scope

## Place in the sequence

- **Blocked by:** —.
- **Blocks:** T5 — Issue and verify expiring channel-bound profile proofs, T6 — Implement bounded async FACEIT profile verification.
- **Wave:** 1.
- **Lane:** Shared files with T6; serialize edits to overlapping files and follow the dependency order.

## Why (user story)

> **As a** Broadcaster
> **I want** the extension to protect my channel's configuration from changes originating in other channels or from viewers
> **So that** my selected FACEIT profile remains under my control.
— `spec.md §4, US-06, verbatim` · full text: [spec.md](../spec.md)

> **As a** Viewer
> **I want** my interaction with an extension in a Twitch channel to leave the channel link unchanged
> **So that** the broadcaster's configuration stays consistent for everyone watching that channel.
— `spec.md §4, US-07, verbatim` · full text: [spec.md](../spec.md)

The verifier establishes the channel authority used by every protected operation.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> authorization.py                  Twitch JWT verification and channel scope
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> - **AuthZ/AuthN impact** — Profile lookup, creating, replacing, unlinking and reading private channel configuration require the authenticated owner of the target Twitch channel. The authorized channel identity determines which association the caller can configure.
— `spec.md §6.1, AuthZ/AuthN impact, verbatim` · full text: [spec.md](../spec.md)

> | Authorization | Require valid HS256 Twitch extension JWT with signed role `broadcaster`, nonempty string `channel_id`, valid expiration and verified signature using the base64-decoded extension secret. The verified channel ID is the only persistence scope. Reject mismatched explicit channel identifiers, where a contract includes one. Viewer and other roles cannot access protected reads, lookup or mutations. | ADR 0001, spec §6.1 |
— `sad.md §8, Authorization, verbatim` · full text: [sad.md](../sad.md)

> S->>S: Verify signature, role, expiry and signed channel scope
> S->>S: Detect target mismatch
> S-->>IA: Deny cross-channel action without private state
— `sad.md §6, Flow 6 — Keep channel configuration isolated (US-06) selected branches, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Verify each protected request. The web client uses the current Extension Helper token from `onAuthorized`. The EBS restricts algorithm to HS256, verifies the signature using the base64-decoded extension secret, requires a valid expiry, nonempty opaque `channel_id`, and role `broadcaster`. Backend channel scope comes from that verified claim. A mismatched explicit channel ID is denied. The local automated test suite signs Twitch-shaped fixtures with a distinct test secret and exercises the same verifier. Local interactive fixtures are isolated to the local test environment. Hosted tests use real Twitch tokens.
— `adr/0001-verify-twitch-extension-jwt.md §Decision outcome, ADR 0001, verbatim` · full text: [0001-verify-twitch-extension-jwt.md](../adr/0001-verify-twitch-extension-jwt.md)

**Fallback:** if a slice is insufficient or contradicts the code, read its full named artifact and follow it. The upstream artifact is authoritative.

## Data delta

No DB changes.

## API contract

All four operations require `Authorization: Bearer TOKEN` using the current Extension Helper token; path `channel_id` must match the verified signed claim. 401 `channel_links.invalid_token` with WWW-Authenticate and 403 `channel_links.access_denied`. No private data returned. Cache-Control no-store.
— `contracts/openapi.yaml §components, BearerAuth, Unauthorized, Forbidden, NoStore, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

## Acceptance criteria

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

- [ ] Add a supported JWT verification dependency (PyJWT) to backend runtime dependencies and update `backend/uv.lock`; use existing settings injection style.
- [ ] Implement one server-side verifier for HS256 signatures with base64-decoded extension secret, valid expiration, nonempty opaque channel ID and broadcaster role. Reject mismatched explicit channel ID.
- [ ] Create independent signed Twitch-shaped test fixtures with a distinct test secret, plus tests for forged, expired, missing or malformed tokens, non-owner and cross-channel requests. Keep tokens and secrets out of logs.

## Edge cases

| Case | Behaviour |
|---|---|
| Missing/tampered/expired JWT | Unauthenticated rejection; no verified scope. |
| Valid viewer or other-channel owner | Forbidden rejection; no private scope. |
| Test fixture | Uses the same verifier with a distinct secret and no production bypass. |

## Definition of Done

- [ ] Authorization tests pass for valid broadcaster context, invalid JWT, wrong role and mismatched channel; all scope derives from the verified signed claim.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
