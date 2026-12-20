---
id: T7
title: "Enforce rolling per-channel verification allowance"
layer: "app"
deps: []
blocks: ["T8"]
acs: ["AC-02b","AC-04b"]
files_hint: ["backend/app/channels/rate_limit.py","backend/tests/test_channel_rate_limit.py"]
owner: "Backend Lead"
estimate: "4h"
context_budget: "S"
status: "done"
step: "COMMIT"
---

# T7 — Enforce rolling per-channel verification allowance

## Place in the sequence

- **Blocked by:** —.
- **Blocks:** T8 — Orchestrate nickname lookup and eligible preview issuance.
- **Wave:** 1.
- **Lane:** Own lane; can run in parallel with independent tasks.

## Why (user story)

> **As a** Broadcaster
> **I want** to enter a FACEIT nickname and see the resolved profile
> **So that** I can identify the intended player before linking the channel.
— `spec.md §4, US-01, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
> **I want** to explicitly confirm the resolved FACEIT profile
> **So that** my Twitch channel has a saved player association for future match tracking.
— `spec.md §4, US-02, verbatim` · full text: [spec.md](../spec.md)

The quota reservation limits external verification independently for each verified channel.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> rate_limit.py                     per-channel verification quota
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> - Repeated lookup traffic — enforce a per-channel lookup limit and provide retry guidance. The provisional limit and provider adequacy are tracked in the open questions.
— `spec.md §6.1, Repeated lookup traffic, verbatim` · full text: [spec.md](../spec.md)

> | Deadline and rate limits | Bound each provider verification to ten seconds end-to-end. Count outbound nickname and confirmation checks in a rolling per-channel window, ten checks per minute. Respect provider throttling and communicate retry guidance. | ADR 0004, ADR 0005 |
— `sad.md §8, Deadline and rate limits, verbatim` · full text: [sad.md](../sad.md)

> **Chosen:** In-process rolling window of ten external verification requests per channel per minute. Count nickname lookups and confirmation-time revalidation, including attempts that encounter upstream errors. Validate authorization and local input or proof before the atomic quota reservation; requests rejected by the quota never contact FACEIT. Use monotonic time, synchronize reservation, expire stale entries and communicate remaining wait when limited. Preserve the provider's valid retry guidance on upstream throttling. The Project owner confirmed the local MVP quota at API review. Provider quota adequacy at production scale and aggregate production rate remain tracked in SAD §11.
— `adr/0005-limit-verification-per-channel-in-memory.md §Decision outcome, ADR 0005, verbatim` · full text: [0005-limit-verification-per-channel-in-memory.md](../adr/0005-limit-verification-per-channel-in-memory.md)

> | Aggregate FACEIT provider quota | Open question | The Project owner confirmed the local MVP policy of ten verification requests per channel per minute at API review. The provider documents throttling but supplies no numeric quota for the relevant calls. Verify aggregate provider quota and production suitability before public-release verification. See [API sync report](../contracts/api-sync-report.md). | Tech Lead |
— `sad.md §11, Aggregate FACEIT provider quota, abridged` · full text: [sad.md](../sad.md)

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

### AC-04b — error

> **Given** a Broadcaster confirms a previously eligible profile selection
> **When** the confirmation-time check cannot verify the same FACEIT Player ID or its CS2 eligibility
> **Then** the system blocks the save, identifies the applicable reason, provides a correction or retry path, and retains the existing link state.
— `spec.md §5, AC-04b, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Implement one process-local per-channel rolling window with monotonic time, atomic check/reservation, expiration cleanup and ten external attempts per rolling sixty seconds.
- [ ] Return actionable remaining retry interval for local quota denial; caller reserves for lookup and confirmation only after authorized valid input/proof. Count failed outbound attempts; no reset until window elapses or process restart.
- [ ] Use injected clock and concurrency tests for tenth/eleventh reservation, window expiry, independent channel allowances and atomic concurrent admission.

## Edge cases

| Case | Behaviour |
|---|---|
| Ten existing attempts | Eleventh attempt denied until oldest timestamp expires. |
| Concurrent same-channel attempts | Check/reserve is indivisible and no more than ten admitted. |
| Different channels | Independent allowances; no shared local bucket. |

## Definition of Done

- [ ] Unit/concurrency tests pass for exactly ten attempts per rolling minute, retry interval, expiry and per-channel independence.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
