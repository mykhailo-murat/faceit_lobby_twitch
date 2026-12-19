---
status: Accepted
owner: "Tech Lead"
reviewers: ["Project owner"]
updated_at: "2026-12-19"
feature_size: "M"
ticket: ""
---

# 0005 — Limit verification per channel in memory

- **Status:** Accepted
- **Date:** 2026-12-19
- **Deciders:** Project owner and Tech Lead

## Context

Nickname lookup and confirmation both consume FACEIT Data API capacity. The approved testing topology is a single EBS process and the provisional per-channel quota is ten requests per minute. A verified channel may issue multiple independent requests concurrently.

## Decision drivers

- Spec §6.1 requires a per-channel lookup limit and retry guidance.
- The spec §8 provisional local rate is ten lookups per minute per channel.
- Spec §6 requires channel isolation and concurrent local configuration.

## Considered options

1. **In-process rolling window.** Maintain per-channel request timestamps in memory in a single EBS worker, with synchronized check and reservation.
2. **Persistent shared quota.** Record quota reservations transactionally in the database so multiple workers and restarts can share enforcement.

## Decision outcome

**Chosen:** In-process rolling window of ten external verification requests per channel per minute. Count nickname lookups and confirmation-time revalidation, including attempts that encounter upstream errors. Validate authorization and local input or proof before the atomic quota reservation; requests rejected by the quota never contact FACEIT. Use monotonic time, synchronize reservation, expire stale entries and communicate remaining wait when limited. Preserve the provider's valid retry guidance on upstream throttling. The Project owner confirmed the local MVP quota at API review. Provider quota adequacy at production scale and aggregate production rate remain tracked in SAD §11.

## Consequences

**Positive**

- Independent channels have independent local allowances.
- The MVP needs no additional persistent quota table or external coordination service.

**Negative**

- Counters reset on restart and apply to only one process.
- Shared upstream provider quota can still throttle requests from different channels.

**Neutral**

- Revisit limiter coordination before multi-worker deployment and verify aggregate provider quota and production suitability before public-release verification, as recorded in the [API sync report](../contracts/api-sync-report.md).

## Links

- [Specification](../spec.md) §6.1, §8, AC-02b
- [SAD](../sad.md) §4, §7, §8
- [Related ADR](0004-bound-asynchronous-faceit-verification.md)
