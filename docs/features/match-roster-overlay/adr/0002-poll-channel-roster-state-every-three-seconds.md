---
status: Accepted
owner: "Tech Lead"
reviewers: ["Tech Lead", "Security Lead"]
updated_at: "2026-12-20"
feature_size: "M"
ticket: "match-roster-overlay"
---

# 0002 — Poll channel roster state every three seconds

- **Status:** Accepted
- **Date:** 2026-12-20
- **Deciders:** Project owner and Tech Lead
## Context

Desktop and mobile viewer sessions need initial state, prompt updates to eligibility, terminal and link changes, and independent local interaction. The current service has request-response endpoints. The accepted visibility targets are p95 ≤ 10 s and viewer-state read p95 ≤ 500 ms for ten concurrent local sessions.

## Decision drivers

- Spec AC-04, AC-06, AC-08, AC-12b and §6 require current state after reopening, timely removal, and a fixed grace-expiry deadline.
- The EBS owns channel authorization and the canonical persisted roster; viewer traffic must not fan out to FACEIT.
- One EBS process is the initial deployment constraint.

## Considered options

1. **Read-only polling every three seconds.** Initial/on-resume fetch and regular channel-scoped snapshots from EBS.
2. **Twitch PubSub plus initial read.** Push updates and retain initial/reconciliation reads; handle broadcaster-scoped subscription, missed messages and reconnects.
3. **Server-sent events plus initial read.** Establish long-lived authorized stream connections with reconnect and token-expiry handling.

## Decision outcome

**Chosen:** Option 1, confirmed by the project owner. An authorized visible viewer reads immediately on entry, after an auth-context change and after visibility restoration, then at three-second intervals. Allow at most one in-flight poll per mounted viewer, with an owner-approved three-second end-to-end client deadline covering network and response decoding; abort on expiry and ignore late completion. A timeout clears the displayed roster just as an unsuccessful EBS read does, even when the prior roster was healthy. Resume polling or retry after the applicable backoff until a successful authorized snapshot is received. Polls read the canonical committed snapshot only, without contacting FACEIT. Suspend polling when the host hides the viewer or the mobile view unmounts, and reconcile on reopen. Apply fresh token and context generation to each request; abort/ignore obsolete responses. Do not cache protected results in browser or intermediaries.

Return the current match identity and eligibility/failure state including the remaining grace interval when applicable. The server enforces expiry at read time; the client schedules local hiding using the remaining grace interval conservatively measured from request start so it cannot exceed the server deadline. Reserve the specified 500 ms UI response budget before this inferred deadline for DOM update scheduling. Server eligibility and the original 60-second bound remain authoritative. A valid newer response can restore visibility. The grace variant includes the original interruption start in UTC milliseconds as a stable interval identity. Clamp response-derived deadlines only within the same interval for the same channel and roster, so an unobserved recovery can be followed by a new legitimate grace interval. When channel context becomes invalid or a roster read itself fails, clear displayed data and surface an appropriate hidden/unavailable state until a successful authorized read. This distinct failure path does not extend the FACEIT grace period. Verify a hung-read case with an unresolved transport promise from a previously healthy snapshot and ensure deadline expiry clears and later successful authorized reads restore the correct state. Reset the selected team when the match or linked player changes, becomes ineligible or the host is reopened.

## Consequences

- **Positive** — No push infrastructure and no viewer-triggered provider calls. Initial, reconnect and periodic reads use one contract and existing UI generation-counter patterns.
- **Negative** — Read load grows with visible sessions; polls can add up to one interval to propagation and network races require disciplined cancellation. Hosted measurements and the rate policy in ADR 0007 determine scaling.
- **Neutral** — PubSub or streaming can be evaluated later if measured polling load or latency requires it; they would still read the same canonical state.

## Links

- [Spec §6](../spec.md#6-non-functional-requirements) · [SAD §4](../sad.md#4-solution-strategy)
- [ADR 0004](0004-store-canonical-match-and-player-selection-state.md) · [ADR 0007](0007-limit-viewer-and-webhook-traffic-separately.md)
