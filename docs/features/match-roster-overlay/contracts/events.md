---
status: Draft
owner: "Backend Lead"
reviewers: ["Tech Lead", "Security Lead"]
updated_at: "2026-12-20"
feature_size: "M"
---

# Events — match-roster-overlay

Async boundaries derived from [SAD §6](../sad.md#6-runtime-view), [the data model](../data-model.md) and accepted ADRs [0003](../adr/0003-persist-notifications-before-acknowledging-delivery.md), [0004](../adr/0004-store-canonical-match-and-player-selection-state.md) and [0005](../adr/0005-schedule-bounded-match-verification-in-ebs.md). The EBS callback, durable SQLite work and in-process scheduler comprise the async flow. The logical internal event names below identify data handoff responsibilities and their version. No event bus, external internal-event endpoint, or additional event envelope table is required. Desktop and mobile clients consume only the read-only HTTP snapshot.

## Channel: FACEIT lifecycle callback

- **Producer:** configured FACEIT user-scoped test subscription for statically enrolled profiles.
- **Consumer:** `receiveFaceitNotification`, EBS match intake at `POST /api/v1/matches/faceit/webhook`.
- **Authentication:** independently configured `X-Faceit-Webhook-Token` header, constant-time comparison before streaming/parsing JSON. No browser or viewer bearer credential is accepted.
- **Delivery:** incoming POST notification, potentially duplicated, delayed, reordered or missing. FACEIT's redelivery policy is not assumed. Success means durable disposition for supported events or ignored unsupported event under the HTTP contract.
- **Ordering:** no assumed global or per-match delivery order. Source timestamp and defensible lifecycle progression only support candidate re-observation. Terminal evidence and player high-water dominate receipt ordering.

The external wire schema is [FaceitNotification in OpenAPI](openapi.yaml). The [FACEIT webhook reference](https://docs.faceit.com/docs/webhooks/) lists the supported user subscription events and header authentication capability. Local [verification evidence](../../../faceit-verification.md#first-verified-faceit-delivery) and sanitized captures confirmed `event`, `payload.id`, `event_id`, RFC 3339 `timestamp`, `transaction_id`, integer `retry_count` and `version`. Creation can omit teams. Ready/finish deliveries may include `payload.teams[]` with `roster[].id`. No actual player IDs or credentials are included in this contract.

### External event mapping

| FACEIT wire event (`event`) | Logical normalized event | Durable disposition |
|---|---|---|
| `match_object_created` | `matches.lifecycle_received.v1` | Discover identified candidate and coalesce bounded known-match work. |
| `match_status_configuring` | `matches.lifecycle_received.v1` | Record relevant preparation signal and coalesce verification without confirming gameplay. |
| `match_status_ready` | `matches.lifecycle_received.v1` | Record readiness signal, which may precede gameplay, and recheck details. |
| `match_status_finished` | `matches.terminal_observed.v1` | Persist event receipt, terminal state `finished`, clear match-wide validity and fence work immediately. |
| `match_status_cancelled` | `matches.terminal_observed.v1` | Same terminal rules with state `cancelled`. |
| `match_status_aborted` | `matches.terminal_observed.v1` | Same terminal rules with state `aborted`. |

Every supported event receives the normalized receipt and appropriate durable mutation together. All other authenticated well-shaped names, including demo-related events, are ignored without a match receipt or new work. Source admission applies to valid received notifications, including duplicates and ignored events.

## Event: `matches.lifecycle_received.v1`

**Producer:** EBS intake upon supported authenticated notification. **Consumer:** durable match-work scheduling service within the same transaction and subsequently the lifespan-managed scheduler. **Origin:** SAD US-01, US-05 and US-07, notification receipt, coalesced work, deduplication and genuine subsequent notification after exhaustion.

Normalized receipt projection (not the provider's wire format):

```json
{
  "event_key": "fixture-normalized-receipt-key",
  "faceit_match_id": "fixture-match-a",
  "event_type": "match_status_ready",
  "source_event_id": "fixture-event-ready",
  "source_timestamp_ms": 1797768120000,
  "received_at_ms": 1797768121000
}
```

| Field | Type and requirement | Source |
|---|---|---|
| `event_key` | Nonempty string, required | Computed deterministic key, `match_event_receipts.event_key` |
| `faceit_match_id` | Nonempty bounded opaque string, required | `payload.id` → `match_event_receipts.faceit_match_id` |
| `event_type` | Supported lifecycle enum, required | `event` → `match_event_receipts.event_type` |
| `source_event_id` | Nonempty string or null, required in normalized representation | Optional `event_id` → receipt |
| `source_timestamp_ms` | UTC epoch milliseconds or null | Optional RFC 3339 `timestamp`, normalized |
| `received_at_ms` | UTC epoch milliseconds, required | Service observation clock |

Core event fields are validated before durable receipt. `transaction_id`, retry count and envelope version can be validated if provided. Retry count, raw body, unrelated fields and credentials are never persisted as receipt identity. Positive participant hints are extracted independently from usable `payload.teams[].roster[].id`, stored in `match_candidate_players`, and cannot form a roster or select a match. Missing or unusable hints have no effect on an otherwise valid disposition.

**Idempotency:** hash an unambiguous canonical encoding of match ID, event type and event ID if present. With no ID prefer validated source timestamp. Without either, conservatively deduplicate by match/type. Keep retry counters and arrival time outside the key. If inconsistent optional metadata is supplied, reject the first invalid shape before any mutation. Retain receipts throughout this MVP with no expiry. A distinct receipt is insufficient on its own to reopen an exhausted cycle without genuinely later trusted source evidence or a provable forward transition. Terminal events ignore older nonterminal ordering.

**Retry/exhaustion:** the intake does not automatically retry the external delivery. Missing/invalid authentication, malformed body, over-limit traffic and failed/ambiguous commit have distinct responses per OpenAPI. A repeated valid delivery can safely resolve its previous accepted disposition. A valid supported event gets 204 only after durable success, including duplicate of a committed receipt. Unsupported valid events return 204 without persistent match mutation. Record sanitized rejection and overload counts without raw payload.

## Event: `matches.verification_due.v1`

**Producer:** normalized intake, previous verification completion or startup reconciliation. **Consumer:** the EBS lifespan-managed due-work loop. **Origin:** SAD US-01/05/07 claim due generation, bounded observation and active recovery.

Durable work projection (a SQLite record, not a published broker message):

```json
{
  "faceit_match_id": "fixture-match-a",
  "work_state": "scheduled",
  "generation": 1,
  "claimed_generation": null,
  "observation_started_at_ms": 1797768121000,
  "next_due_at_ms": 1797768121000,
  "consecutive_failures": 0,
  "last_outcome": "pending"
}
```

| Field | Type and constraints | Source |
|---|---|---|
| `faceit_match_id` | Opaque match key | `match_verification_work.faceit_match_id` |
| `work_state` | `scheduled`, `exhausted`, `stopped_terminal`, `stopped_superseded` | Work state |
| `generation` | Nonnegative monotonic integer | Work fencing counter |
| `claimed_generation` | Integer or null | Outstanding committed claim marker |
| `observation_started_at_ms` | UTC epoch milliseconds or null | Bounded observation cycle origin |
| `next_due_at_ms` | UTC epoch milliseconds or null | Scheduled work has a due time |
| `consecutive_failures` | Integer 0 through 4 | Work attempt state |
| `last_outcome` | `pending`, `preparing`, `eligible`, `unavailable`, `invalid`, `terminal` | Latest normalized verification disposition |

A conditional claim advances and commits the generation/claim marker before provider I/O. Only one verification can be in flight across the MVP process. Abandoned claims are fenced and rescheduled on startup. Startup also marks overdue/abandoned persisted active rosters for recheck before they can be shown. No retry or restart extends an established failure interval.

## Provider boundary: match detail verification

EBS requests `GET https://open.faceit.com/data/v4/matches/{match_id}` only for admitted, known due work. Use the independent server-side FACEIT Data API credential, fixed origin and bounded transport already present in the integration layer. The [FACEIT Data API reference](https://docs.faceit.com/api/data/#tag/Matches) defines this match details resource. The local probe extracted `teams.<faction>.roster[].player_id` and `nickname` and verified ongoing matchmaking with two five-member rosters. Keep API key, payload and upstream error text server-side.

| Provider data | Normalized behavior |
|---|---|
| `match_id` equals claimed known identity | Required before trusting detail evidence. Mismatch is unsuccessful verification, not contradictory membership evidence. |
| `game` = `cs2` and `competition_type` = `matchmaking` | Required baseline eligibility scope. No tournament or other mode managed by this increment. |
| `status` = `ONGOING`, positive integral `started_at` in source epoch seconds | Required for eligible gameplay; confirmed start establishes ordering. Missing/unreliable start means no eligible new roster. |
| Status explicitly recognized as normal preparation (`CREATED`, `CONFIGURING`, `READY` as initial supported detail-state mapping) | Continue bounded quiet observation. Locally captured details confirm ongoing and finished only, so these pregame detail-state names must be exercised with fixtures and verified during hosted testing. Unknown detail statuses remain unsuccessful verification. Nonterminal lifecycle notifications alone cannot establish gameplay or publish teams. |
| Trusted terminal status corresponding to finished, cancelled or aborted | Persist terminal state and clear visibility (even if roster fields are absent). Local data confirms finished. Other terminal variants are supported by the documented notifications and require hosted/injected verification. |
| `teams.faction1` and `teams.faction2` | Explicit source positions 1 and 2. Do not infer position from object order or current gameplay side. Optional `name` gives display label. |
| Each faction's `roster[]` | Preserve original order with exactly five entries per team. Ten distinct nonempty `player_id` values and nonempty `nickname` values are required. |
| Missing, incomplete or untrusted required provider information | Retry under bounded work policy. Never publish a partial candidate. A trusted contradictory new roster invalidates affected eligibility immediately, distinct from transport/detail identity verification failure. |
| Provider HTTP 401/403/404/429/503, network/timeout, malformed unexpected response | Unsuccessful verification. A generic 404 is not terminal evidence. Honor valid upstream Retry-After as minimum cooldown. |

Only a validated eligible response reaches canonical replacement/selection. Trusted complete membership removal immediately disqualifies the affected player while retaining its high-water. A trusted structural contradiction clears match-wide validity. All writes are conditionally committed for the claimed generation.

## Event: `matches.verification_completed.v1`

**Producer:** EBS verification service after a typed provider outcome. **Consumer:** canonical match and per-player selection mutation in the same EBS, under current claim fencing. **Origin:** SAD US-01/05/07 provider response, conditional completion, authoritative invalidation, grace and recovery.

Completion projection for a successful eligible verification:

```json
{
  "faceit_match_id": "fixture-match-a",
  "claimed_generation": 2,
  "last_outcome": "eligible",
  "gameplay_started_at": 1797768315,
  "last_eligible_verified_at_ms": 1797768316000
}
```

Required fields are match identity, claimed generation and outcome. Confirmed start and last eligible verification time are supplied only for eligible confirmation. The normalized ordered team/player records accompany an eligible confirmation using the canonical `matches`, `match_teams` and `match_roster_players` fields in the [data model](../data-model.md); they are not separately published. The failure outcome has service observation time for setting the first failure instant on previously active state. The terminal outcome supplies the verified terminal disposition and observed time. Data shape and persistence use the actual current claim, affected match and bounded work semantics. No completion payload is exposed directly through HTTP.

A complete atomic write replaces canonical membership, conditionally advances each participant's latest match on strictly newer confirmed start, retains player high-water after invalidation and schedules next work or stops it. A mismatched generation drops the obsolete completion. Viewer snapshots read committed state afterward.

## Event: `matches.terminal_observed.v1`

**Producer:** authenticated terminal notification intake or trusted provider verification result. **Consumer:** canonical match lifecycle, work scheduler and indirectly current-link snapshot resolver. **Origin:** SAD US-05 terminal mutation concurrent with verification, late duplicate and subsequent read.

```json
{
  "faceit_match_id": "fixture-match-a",
  "lifecycle_state": "finished",
  "terminal_observed_at_ms": 1797770700000
}
```

The match ID, normalized terminal state and UTC first observed terminal time are required. The transaction creates or updates the terminal tombstone, records accepted receipt for callback-originated events, marks roster invalid and fences or stops existing work. Preserve each player's latest-match/start high-water and any different newer selection. Duplicate and delayed nonterminal notification cannot clear the tombstone. A terminal event for an old match never removes a newer player selection. No provider retrieval is needed to authorize terminal clearing after valid notification.

## Idempotency, retries and exhaustion

| Mechanism | Policy |
|---|---|
| Callback acceptance | Independent auth, 1 MiB streamed body cap, minimum shape and 120 authenticated valid events per rolling minute per configured source, including duplicate and ignored events. 429 includes local Retry-After. |
| Provider admission | One verification in flight, at most 30 starts per rolling minute, honor valid upstream cooldown. Leave work durably due under backpressure. |
| Candidate preparation | Observe every five seconds, within fifteen minutes from first accepted discovery of the cycle. Ordinary preparation is a quiet no-roster state. |
| Transient/incomplete candidate verification | Initial failed attempt plus up to three retries after five, ten and twenty seconds, bounded by observation window. After exhaustion keep inactive due-work disposition, no unconfirmed roster is exposed. |
| Active regular verification | Every fifteen seconds while any player's high-water points to the match, subject to provider admission. |
| Previously active failure | Retry after five, ten and twenty seconds. After series exhaustion, keep limited recovery scheduled no faster than thirty seconds until terminal or full supersession. First observed failure fixes the maximum 60-second grace period. |
| Dead-letter equivalent | Retain exhausted candidate work in SQLite. No broker queue or permanent dead-letter termination for previously active work. Genuine later event can start a new candidate cycle if not terminal. |
| Recovery and stale results | Reclaim abandoned due work on process restart under a new generation. Preserve fixed grace deadline and hide overdue active state until eligible recheck. Conditional completion cannot overwrite a committed terminal or newer selection. |

The scheduler does not discover unknown live matches solely from player history. Each viewer polls the single protected read endpoint and never triggers provider calls or durable interaction state. No outgoing roster-update event is necessary because the agreed delivery mechanism is polling.

## Schema registry and evolution

- External request and HTTP response schemas: [OpenAPI 3.1](openapi.yaml).
- Internal normalized projections: [data-model.md](../data-model.md) and this document. Internal names use v1 for traceability, not a new externally published message API.
- Treat additional optional provider fields as forward-compatible. Required identity and lifecycle validation remain strict for the supported event set. Raw event version is source metadata only. Any incompatible future API contract change must follow explicit versioning and changelog review.
- The hosted test phase must validate authenticated callback delivery and the provider status mapping against actual enrolled-player matches. No production subscription, credential or provider quota change is required during the API stage.
