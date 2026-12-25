---
status: Accepted
owner: "Tech Lead"
reviewers: ["Tech Lead", "Security Lead"]
updated_at: "2026-12-20"
feature_size: "M"
ticket: "match-roster-overlay"
---

# 0007 — Limit viewer and webhook traffic separately

- **Status:** Accepted
- **Date:** 2026-12-20
- **Deciders:** Project owner and Tech Lead
## Context

Three-second polling can create significant aggregate read traffic. The receiver is also externally reachable. The existing configuration feature uses an in-process rolling per-channel quota, one EBS process and separate provider calls. The first increment uses at least ten local viewer sessions and pre-enrolled test players.

## Decision drivers

- Spec §6 requires viewer-state read p95 ≤ 500 ms and ten concurrent viewers in local testing.
- Spec §6.1 requires bounded work, credential protection and channel isolation.
- ADR 0002 fixes three-second viewer polling; ADR 0005 bounds match-provider verification separately.

## Considered options

1. **Independent provisional numeric admission limits.** 300 authorized roster reads per rolling minute per channel and 120 authenticated valid webhook admissions per rolling minute for the configured callback source.
2. **Only concurrency and body limits pending quota measurements.** Protect resource size but defer numeric admission controls and leave potential read amplification under load.

## Decision outcome

**Chosen:** Option 1, confirmed by the project owner. Implement separate in-memory rolling windows in the single process: per verified channel roster read admission of 300 per minute, and global per configured authenticated webhook source admission of 120 valid notifications per minute, including duplicates. Apply read limits after successful authentication and scope checks and before resource access; apply callback authentication, bounded body and minimum shape validation before charging the valid source. Denied reads or callback overload produce retry guidance and no protected data or state mutation. Back off viewer polls on throttling. Never acknowledge a webhook as accepted when durable receipt/terminal disposition did not commit. No undocumented guarantee of FACEIT redelivery is assumed for overloaded calls, so record admission rejection counts and investigate even one rejection during the test phase.

Separate provider budget in ADR 0005 covers at most 30 match-verification starts per minute with one in flight, respecting upstream cooldowns. Preserve the existing channel configuration ten-checks-per-minute policy independently. Use bounded limiter memory, expire old keys/windows and avoid exposing raw identity or token values. These provisional local and hosted-test settings are configurable. Reassess before public release using real provider quota and traffic measurements. Host infrastructure can provide additional limits if required; no shared limiter service is introduced now.

## Consequences

- **Positive** — Ten viewers polling at the selected interval fit within one channel's initial quota, and viewer reads cannot amplify FACEIT work. Separate counters protect both workloads and existing configuration semantics.
- **Negative** — Larger channels can hit the initial quota. Lost/rejected delivery under overload may require later reconciliation work. Counters reset on restart and do not coordinate multiple processes.
- **Neutral** — The policy is explicitly a development/hosted-test capacity setting. Revisit shared limits and provider quota before increasing replicas or publicly releasing the extension.

## Links

- [Spec §6/6.1](../spec.md#6-non-functional-requirements) · [SAD §7/§8](../sad.md#7-deployment-view)
- [ADR 0002](0002-poll-channel-roster-state-every-three-seconds.md) · [ADR 0005](0005-schedule-bounded-match-verification-in-ebs.md) · [Prior configuration quota ADR](../../channel-faceit-link/adr/0005-limit-verification-per-channel-in-memory.md)
