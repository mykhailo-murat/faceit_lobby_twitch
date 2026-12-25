---
status: Accepted
owner: "Tech Lead"
reviewers: ["Tech Lead", "Security Lead"]
updated_at: "2026-12-20"
feature_size: "M"
ticket: "match-roster-overlay"
---

# 0003 — Persist notifications before acknowledging delivery

- **Status:** Accepted
- **Date:** 2026-12-20
- **Deciders:** Project owner and Tech Lead
## Context

FACEIT lifecycle notifications identify a match before gameplay. Creation may lack roster data, and a ready notification can precede actual gameplay by minutes. External details calls can fail or delay. The existing webhook probe proves authenticated delivery; production match routes are currently absent.

## Decision drivers

- Spec AC-01b, AC-02, AC-06, AC-07 and AC-10 demand known-candidate retry, immediate terminal invalidation, duplicate safety and rejection of untrusted notifications.
- Provider verification is bounded by spec §6; acknowledgements must not depend on external latency or ephemeral background work.
- MVP uses SQLite and one EBS process.

## Considered options

1. **Persist accepted event identity and match work before replying, then process in the same EBS.** Durable normalized intake and coalesced match work with a lifespan-managed loop.
2. **Fetch details inline before acknowledging.** Simpler sequencing but ties delivery acknowledgement to provider responses and leaves retry behavior dependent on deliveries.
3. **Separate event processing service.** Independent scaling and failure isolation with an additional deployment and coordination cost.

## Decision outcome

**Chosen:** Option 1, confirmed by the project owner. Add the production authenticated FACEIT intake to `app/matches` through the existing FastAPI app. Authenticate before parsing, enforce the existing 1 MiB streaming-body precedent, validate recognized lifecycle event name and opaque bounded `payload.id`, and validate relevant envelope fields when present. The verified captures include `event_id`, `transaction_id`, `timestamp`, `retry_count` and `payload.id`; persist the minimal normalized receipt and a deduplicated identity based on available event identity plus match/event semantics. Exact duplicates do not create work or extend observation or failure deadlines. Invalid/malformed or unauthenticated requests do not mutate state.

Transactionally persist normalized accepted notification and create/coalesce durable verification work keyed by match ID before acknowledging. For authenticated terminal types `match_status_finished`, `match_status_cancelled` and `match_status_aborted`, atomically mark that match terminal and invalidate active visibility and pending verification before success. A terminal notification alone suffices for that match. A nonterminal notification never overrides terminal state. Store only fields necessary for event identity, lifecycle, timing and work; avoid storing raw webhook bodies or credentials. Acknowledge committed duplicates; on failed/unknown commit return a retriable failure, since a repeated delivery cannot corrupt state. Do not assume FACEIT will retry after any particular response.

The durable due-work scheduler in ADR 0005 runs inside the EBS lifespan and can resume committed known-match work after restart. A running verification completes with a generation/claim condition so terminal and newer state cannot be overwritten.

## Consequences

- **Positive** — Provider latency is decoupled from receiving events; successful receipt survives process restart, terminal removal is prompt and duplicate delivery is harmless.
- **Negative** — Intake validation, transactional coalescing and stale-generation safety must be explicitly tested. Durable work can lag under provider throttling, requiring monitoring and bounded retries.
- **Neutral** — Independent processing or a broker later is possible, but deferred until measured scale makes it worthwhile. No claim of provider redelivery guarantees or unknown-match recovery.

## Links

- [Spec AC-01b, AC-06–AC-07b, AC-10](../spec.md) · [SAD §4](../sad.md#4-solution-strategy)
- [ADR 0005](0005-schedule-bounded-match-verification-in-ebs.md) · [ADR 0006](0006-share-token-validation-and-separate-authorization-policies.md)
- [Local verification evidence](../../../faceit-verification.md#first-verified-faceit-delivery) · [FACEIT webhook documentation](https://docs.faceit.com/docs/webhooks/)
