---
status: Accepted
owner: "Tech Lead"
reviewers: ["Tech Lead", "Security Lead"]
updated_at: "2026-12-20"
feature_size: "M"
ticket: "match-roster-overlay"
---

# 0005 — Schedule bounded match verification in the EBS

- **Status:** Accepted
- **Date:** 2026-12-20
- **Deciders:** Project owner and Tech Lead
## Context

Delivered FACEIT notifications provide a match ID, yet ready can precede gameplay by several minutes. Two real ongoing match-detail samples confirmed `ONGOING`, positive start times and `faction1` / `faction2` rosters of five. Provider quotas are not numerically confirmed. The existing EBS uses a bounded HTTPX transport and a single-process topology.

## Decision drivers

- Spec AC-01b and AC-02 require re-verification of already discovered candidates, with ordinary preparation distinct from a provider failure.
- Spec AC-12b and §6 limit temporary-failure visibility to 60 seconds and provider verification to ≤ 10 s.
- A valid terminal notification must invalidate state without waiting for a details request.
- Real start-to-overlay latency is to be measured; wider recovery from unknown missed events is deferred.

## Considered options

1. **Controlled due-work loop.** Check preparation every five seconds up to fifteen minutes, check active matches every fifteen seconds, apply failure backoff, and limit concurrent provider work.
2. **Notification-triggered bounded candidate verification without periodic active reconciliation.** Perform the required follow-up after a candidate notification until gameplay or bounded exhaustion, and retry unsuccessful active checks triggered by relevant notifications. After active confirmation perform no scheduled regular rechecks without a notification. This reduces traffic but delays detecting a known-match change or provider recovery when no further notification arrives.
3. **Two-second verification of known matches.** Lower polling delay but greater provider traffic and quota uncertainty, requiring evidence of supported capacity.

## Decision outcome

**Chosen:** Option 1, confirmed by the project owner. Use one asynchronous lifespan-managed loop, backed by durable per-match work records in SQLite. Claim work in a short transaction and verify via shared server-side FACEIT transport outside the write transaction. At most one match verification is in flight across the MVP process, with at most 30 admitted match-verification starts per rolling minute. Use the existing provider request protection (bounded 9.9-second transport deadline within spec's ≤ 10 s, response byte limit, fixed API origin, no redirects, typed outcome parsing). Account for the existing independent configuration quota and honor provider `Retry-After` for the match scheduler as a minimum cooldown. Under quota or provider backpressure, leave work durably due rather than spawning parallel retries.

- **Candidate preparing:** recheck every five seconds within fifteen minutes from the first accepted discovery for that observation cycle. A normal pre-game response is not temporary unavailability. A valid terminal result stops work. A genuinely later relevant notification may initiate a new bounded cycle after exhaustion; duplicate receipt does not reset the window.
- **Eligible current match:** recheck every fifteen seconds while it remains potentially selected for at least one current player high-water, to detect known-match changes and transient provider loss. Confirmed terminal outcomes stop ordinary work; fully superseded matches need no active periodic verification. An eligible response with equal start and no selected players leaves an indeterminate exhausted candidate if any canonical member is unfenced. A genuinely later lifecycle event may reopen a bounded candidate cycle, including older prematurely stopped rows; existing permanent fences remain authoritative. A previous valid selection invalidated by new contradictory details can be reverified without restoring an older selection.
- **Transient or incomplete verification:** retry after five, ten and twenty seconds following consecutive failures, while the candidate observation window allows. For a candidate, exhaustion hides all unconfirmed roster data and waits for another relevant notification. For a known previously active match, continue recovery attempts no more frequently than every thirty seconds after that retry series until terminal or full supersession; successful eligible confirmation resets failure and backoff state. Repeated failures do not extend visibility.
- **Grace:** transactionally record the UTC instant when the first unsuccessful verification is observed in a continuous provider interruption. The effective deadline is that instant plus the owner-approved 60 seconds. Store it once, never move it forward for subsequent failures. At expiry a read fails closed for that roster and the browser's local expiry closes any displayed list. A valid terminal, link change, newer match or contradictory roster invalidates earlier. A successful eligible verification resets the interruption, and a subsequent distinct outage starts a new interval.
- **Work safety:** persist due time, attempt/observation context and a generation/claim marker. Coalesce notifications, prioritize prompt new-match/terminal handling without starving due work, and conditionally commit results only for the claimed current record. On single-worker startup, release abandoned claims and resume due records. A persisted active roster that is overdue for verification after downtime is hidden until rechecked, and restart alone does not start a new failure grace interval. Retain any stored failure deadline. Graceful shutdown stops intake scheduling, cancels outstanding I/O and leaves work recoverable after commit. A failed transaction may be safely retried under the same domain invariants. Record each normalized verification outcome and its original timestamp durably against its claim before publishing canonical changes. On startup replay still-current saved results before abandoning unrecorded claims. Terminal intake consumes the precedence of an eligible current-generation observation atomically before clearing the journal, without publishing a terminal roster. The single scheduler orders terminal intake against registration of provider results and makes the captured memory observation available to intake if journal persistence failed. The durable current claim and journal remain authoritative. A terminal transaction that commits before registration fences the later result; a failed terminal transaction leaves the observation retryable. A recovered eligible result advances selection and fences the old identity, while the new roster waits for immediate fresh confirmation. When no durable observation exists for an abandoned claim, possible affected memberships are unknown; fail closed for potentially displaced players until trustworthy recovery evidence resolves uncertainty. A permanent player-specific candidate fence proves independence. Separate emergency reconciliation continues after ordinary candidate exhaustion no more frequently than every thirty seconds, subject to the same provider budget and cooldown, and resumes older exhausted recovery rows at startup. Incomplete or preparing replies do not clear unknown precedence. Terminal evidence immediately invalidates the match and fences ordinary work; when membership is still unknown, recovery-only verification continues on the terminal identity until trusted terminal details establish complete membership and reliable gameplay start. Such details reconcile precedence without restoring a roster or reversing the terminal tombstone.

Use local test parameters as configurable settings and measure actual readiness-to-visibility and provider consumption. No aggregate upstream numeric quota has been established; existing configuration operations also use FACEIT. The provisional numbers do not constitute a provider quota commitment. Adjust based on measurements without relaxing the 60-second display bound.

## Consequences

- **Positive** — Durable visibility rules, bounded provider work, automatic detection after ready and recovery of known active matches.
- **Negative** — A single worker or provider cooldown may delay candidate checks and affect the availability p95 under load. Fifteen-minute observation exhaustion may miss an unusually long preparation. Known active work continues at a limited cadence during persistent failure; monitor and revisit capacity.
- **Neutral** — No broker or independent worker deployment initially. Multi-process scheduling would need shared lease/leader coordination and shared provider quota before rollout.

## Links

- [Spec §5–6 and §8](../spec.md) · [SAD §4, §6–8](../sad.md#4-solution-strategy)
- [ADR 0003](0003-persist-notifications-before-acknowledging-delivery.md) · [ADR 0004](0004-store-canonical-match-and-player-selection-state.md) · [Prior provider deadline ADR](../../channel-faceit-link/adr/0004-bound-asynchronous-faceit-verification.md)
- [FACEIT notification evidence](../../../faceit-verification.md#first-verified-faceit-delivery) · [FACEIT Data API](https://docs.faceit.com/api/data/)
