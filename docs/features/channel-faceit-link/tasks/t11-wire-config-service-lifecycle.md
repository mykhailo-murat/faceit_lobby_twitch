---
id: T11
title: "Wire channel configuration resources and protected service settings"
layer: "wiring"
deps: ["T10"]
blocks: ["T12"]
acs: ["AC-02b","AC-16","AC-18"]
files_hint: ["backend/app/main.py","backend/app/channels/settings.py","backend/tests/test_channel_wiring.py","backend/tests/test_health.py"]
owner: "Backend Lead"
estimate: "6h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T11 — Wire channel configuration resources and protected service settings

## Place in the sequence

- **Blocked by:** T10 — Expose channel-scoped read and conditional unlink use cases.
- **Blocks:** T12 — Serve authorized configuration read and preview API.
- **Wave:** 6.
- **Lane:** Shared files with T12; serialize edits to overlapping files and follow the dependency order.

## Why (user story)

> **As a** Broadcaster
> **I want** the extension to protect my channel's configuration from changes originating in other channels or from viewers
> **So that** my selected FACEIT profile remains under my control.
— `spec.md §4, US-06, verbatim` · full text: [spec.md](../spec.md)

> **As a** Viewer
> **I want** my interaction with an extension in a Twitch channel to leave the channel link unchanged
> **So that** the broadcaster's configuration stays consistent for everyone watching that channel.
— `spec.md §4, US-07, verbatim` · full text: [spec.md](../spec.md)

The application factory supplies the configured and confined resources needed by protected channel operations.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> main.py                             application assembly and resource lifetimes (existing)
> db.py                               shared Base and session factory conventions (existing)
> integrations/faceit/
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> - Accidental disclosure of confidential credentials — keep credentials confined to the service and restrict configuration responses to the data required by the feature.
— `spec.md §6.1, Accidental disclosure of confidential credentials, verbatim` · full text: [spec.md](../spec.md)

> For hosted testing, configure the public HTTPS EBS address in Twitch's extension settings, register the permitted connection source and restrict API CORS to approved local or hosted extension origins. The deployed EBS needs its own runtime configuration for the extension secret, preview signing secret, FACEIT service key and database path. Local test configuration and credentials are isolated from hosted deployment. Use a persistent disk and apply Alembic migrations before serving the new feature.
— `sad.md §7, For hosted testing, verbatim` · full text: [sad.md](../sad.md)

> | Logging and privacy | Log categories, duration and request correlation without raw tokens, confidential keys or sensitive payloads. Scope configuration responses to confirmed public display metadata and authorized channel state, and prevent inappropriate browser/intermediary caching of private responses. | Spec §6.1 |
— `sad.md §8, Logging and privacy, verbatim` · full text: [sad.md](../sad.md)

> **Chosen:** Verify each protected request. The web client uses the current Extension Helper token from `onAuthorized`. The EBS restricts algorithm to HS256, verifies the signature using the base64-decoded extension secret, requires a valid expiry, nonempty opaque `channel_id`, and role `broadcaster`. Backend channel scope comes from that verified claim. A mismatched explicit channel ID is denied. The local automated test suite signs Twitch-shaped fixtures with a distinct test secret and exercises the same verifier. Local interactive fixtures are isolated to the local test environment. Hosted tests use real Twitch tokens.
— `adr/0001-verify-twitch-extension-jwt.md §Decision outcome, ADR 0001, verbatim` · full text: [0001-verify-twitch-extension-jwt.md](../adr/0001-verify-twitch-extension-jwt.md)

> **Chosen:** Signed expiring proof, valid for ten minutes. Use a separate server-only signing secret and explicit token purpose, with signature, expiry, verified channel scope and selected Player ID. The browser retains only the current proof in memory, clears it on nickname edits, new searches, cancellation or expiry, and ignores superseded lookup responses. The EBS verifies the proof before contacting FACEIT by Player ID and checks identity and CS2 eligibility again. Only successful revalidation produces a durable link.
— `adr/0003-sign-expiring-profile-previews.md §Decision outcome, ADR 0003, verbatim` · full text: [0003-sign-expiring-profile-previews.md](../adr/0003-sign-expiring-profile-previews.md)

> **Chosen:** Asynchronous provider adapter. Add a lifespan-managed async HTTP client (HTTPX) under the existing FACEIT integration boundary. Wrap the complete awaited verification request, response consumption and validation in an overall ten-second deadline, with appropriately bounded transport timeouts, bounded response size and no automatic provider retries. Use the Data API exact nickname lookup and lookup by Player ID. Validate response identity, public link and CS2 game information, distinguishing confirmed absence, rejected nickname, temporary errors and throttling. Execute short SQLite repository calls in a worker thread with sessions created and closed there, after verification. The detailed dependency pin and adapter interfaces follow during implementation planning.
— `adr/0004-bound-asynchronous-faceit-verification.md §Decision outcome, ADR 0004, verbatim` · full text: [0004-bound-asynchronous-faceit-verification.md](../adr/0004-bound-asynchronous-faceit-verification.md)

> **Chosen:** In-process rolling window of ten external verification requests per channel per minute. Count nickname lookups and confirmation-time revalidation, including attempts that encounter upstream errors. Validate authorization and local input or proof before the atomic quota reservation; requests rejected by the quota never contact FACEIT. Use monotonic time, synchronize reservation, expire stale entries and communicate remaining wait when limited. Preserve the provider's valid retry guidance on upstream throttling. The Project owner confirmed the local MVP quota at API review. Provider quota adequacy at production scale and aggregate production rate remain tracked in SAD §11.
— `adr/0005-limit-verification-per-channel-in-memory.md §Decision outcome, ADR 0005, verbatim` · full text: [0005-limit-verification-per-channel-in-memory.md](../adr/0005-limit-verification-per-channel-in-memory.md)

**Fallback:** if a slice is insufficient or contradicts the code, read its full named artifact and follow it. The upstream artifact is authoritative.

## Data delta

No DB changes.

## API contract

Internal — no API surface.

## Acceptance criteria

### AC-02b — error

> **Given** a Broadcaster searches for a FACEIT profile
> **When** the provider is temporarily unavailable, exceeds the verification timeout, or reports a lookup limit
> **Then** the system explains the applicable temporary failure or lookup restriction, offers retry guidance, and preserves the existing link state. A profile-not-found result is reserved for a confirmed absence.
— `spec.md §5, AC-02b, verbatim` · full text: [spec.md](../spec.md)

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

- [ ] Extend `create_app` lifespan to assemble injected session factory, async provider client, verifier, separate preview secret, one-process quota and channels service with correct teardown. Prefer test injection over global state and preserve the existing health entry point.
- [ ] Read runtime configuration for Twitch extension secret, preview signing secret, existing FACEIT_API_KEY, permitted HTTPS EBS/CORS origins and database URL. Fail closed for protected configuration if required credentials are unavailable; keep local test credential injection isolated from hosted configuration.
- [ ] Configure approved origins only, allow Authorization/JSON requests, expose Retry-After for permitted browser consumers, and avoid credential or proof leakage in diagnostics. Wire no private data into the viewer.
- [ ] Test app lifespan construction/cleanup, independent app/test secrets, missing credential denial, CORS allowlist and existing health/migration smoke path.

## Edge cases

| Case | Behaviour |
|---|---|
| Missing or bad secret configuration | No protected operation can gain authority. |
| Repeated app startup/teardown | Client and engine cleanly close; quota is process-local. |
| Unapproved origin | No approved CORS response; authorization remains mandatory regardless of origin. |

## Definition of Done

- [ ] Wiring/health tests pass with isolated injected test configuration, lifecycle cleanup, fail-closed protected settings and CORS policy.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
