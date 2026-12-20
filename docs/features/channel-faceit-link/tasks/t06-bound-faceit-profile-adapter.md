---
id: T6
title: "Implement bounded async FACEIT profile verification"
layer: "infra"
deps: ["T4"]
blocks: ["T8"]
acs: ["AC-01","AC-02","AC-02b","AC-03","AC-04b"]
files_hint: ["backend/app/integrations/faceit/client.py","backend/pyproject.toml","backend/uv.lock","backend/tests/test_faceit_client.py"]
owner: "Backend Lead"
estimate: "8h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T6 — Implement bounded async FACEIT profile verification

## Place in the sequence

- **Blocked by:** T4 — Verify Twitch extension owner JWT and derive channel scope.
- **Blocks:** T8 — Orchestrate nickname lookup and eligible preview issuance.
- **Wave:** 2.
- **Lane:** Shared files with T4; serialize edits to overlapping files and follow the dependency order.

## Why (user story)

> **As a** Broadcaster
> **I want** to enter a FACEIT nickname and see the resolved profile
> **So that** I can identify the intended player before linking the channel.
— `spec.md §4, US-01, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
> **I want** to explicitly confirm the resolved FACEIT profile
> **So that** my Twitch channel has a saved player association for future match tracking.
— `spec.md §4, US-02, verbatim` · full text: [spec.md](../spec.md)

The adapter isolates public FACEIT profile resolution from extension configuration and classifies dependency failures.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> client.py                         production Data API adapter
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> | FACEIT verification timeout | ≤ 10 s | Simulated delayed and unavailable provider responses, measuring time to a terminal success or actionable error |
— `spec.md §6, FACEIT verification timeout, verbatim` · full text: [spec.md](../spec.md)

> | FACEIT provider | Server-only authenticated requests, trimmed exact nickname search, canonical nickname, stable ID, validated public FACEIT link and game data containing linked CS2 account. Do not persist data until explicit successful confirmation by ID. | ADR 0003, ADR 0004 |
— `sad.md §8, FACEIT provider, verbatim` · full text: [sad.md](../sad.md)

> S->>X: Resolve exact nickname within verification deadline
> alt Provider rejects nickname
> else Provider confirms absent profile
> else Provider throttles
> else Provider unavailable, malformed response or timeout
> S->>S: Validate returned profile and check CS2 eligibility
— `sad.md §6, Flow 1 — Find a FACEIT profile (US-01) selected branches, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Asynchronous provider adapter. Add a lifespan-managed async HTTP client (HTTPX) under the existing FACEIT integration boundary. Wrap the complete awaited verification request, response consumption and validation in an overall ten-second deadline, with appropriately bounded transport timeouts, bounded response size and no automatic provider retries. Use the Data API exact nickname lookup and lookup by Player ID. Validate response identity, public link and CS2 game information, distinguishing confirmed absence, rejected nickname, temporary errors and throttling. Execute short SQLite repository calls in a worker thread with sessions created and closed there, after verification. The detailed dependency pin and adapter interfaces follow during implementation planning.
— `adr/0004-bound-asynchronous-faceit-verification.md §Decision outcome, ADR 0004, verbatim` · full text: [0004-bound-asynchronous-faceit-verification.md](../adr/0004-bound-asynchronous-faceit-verification.md)

**Fallback:** if a slice is insufficient or contradicts the code, read its full named artifact and follow it. The upstream artifact is authoritative.

## Data delta

No DB changes.

## API contract

Internal — no API surface.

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

### AC-04b — error

> **Given** a Broadcaster confirms a previously eligible profile selection
> **When** the confirmation-time check cannot verify the same FACEIT Player ID or its CS2 eligibility
> **Then** the system blocks the save, identifies the applicable reason, provides a correction or retry path, and retains the existing link state.
— `spec.md §5, AC-04b, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Add compatible production HTTPX async client dependency and lock; keep diagnostic probes isolated. Accept injected client/base URL/key for controlled tests.
- [ ] Implement exact nickname lookup and exact Player ID retrieval against the FACEIT Data API. Validate returned opaque identity, canonical nickname, usable public FACEIT HTTPS profile URL and linked CS2 eligibility; normalize provider URL representation only as necessary.
- [ ] Bound total awaited verification, including reading/validation, to ten seconds with bounded transport timeouts/response size and no automatic retries. Map confirmed absent/invalid nickname, provider throttle, unavailable/timeout, malformed response and mismatched ID distinctly; preserve retry guidance without exposing provider credentials.
- [ ] Test with mocked transport responses for both lookups, CS2 absent, bad nickname, confirmed absence, throttled, invalid response, mismatched ID and a simulated delayed/unavailable response.

## Edge cases

| Case | Behaviour |
|---|---|
| Provider 404 confirmed absence | Return not-found category only for confirmed absence. |
| Timeout, unavailable or malformed provider response | Return distinct retryable verification category, not absence. |
| FACEIT 429 | Return provider restriction and valid retry guidance. |
| Different ID during confirmation | Return identity mismatch, no verified replacement. |

## Definition of Done

- [ ] Async adapter tests pass for exact lookup and revalidation, CS2 metadata, categorized provider errors, retry guidance and total verification deadline.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
