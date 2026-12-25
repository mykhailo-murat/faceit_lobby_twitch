---
status: Draft
owner: "Backend Lead"
reviewers: []
updated_at: "2026-12-26"
feature_size: "S"
---

# Events — historical-team-stats

[SAD §6, US-05](../sad.md) describes FACEIT event delivery, background collection and atomic publication. The names below identify logical transitions in the EBS. SQLite rows and verification results represent internal messages. The client uses only the [HTTP contract](openapi.yaml).

## Channel: FACEIT lifecycle callback

FACEIT delivers events to the existing `receiveFaceitNotification` handler via `POST /api/v1/matches/faceit/webhook`. The [roster contract](../../match-roster-overlay/contracts/openapi.yaml) defines the format, authentication and responses. Events can arrive late, out of order or more than once. The EBS checks the stored `event_key` before processing. A duplicate creates no new work. Redelivery depends on FACEIT. Intake rejects invalid signatures or formats.

## Event: `matches.lifecycle_received.v1`

- **Producer** — Authenticated FACEIT event intake.
- **Consumers** — Match verification module and EBS scheduler.
- **Payload** — Required fields `event_key: string`, `faceit_match_id: string` and `event_type: string` with values `match_object_created`, `match_status_configuring` or `match_status_ready`. Source time `source_timestamp_ms: integer | null`.
- **Delivery** — Store the receipt and schedule work in one transaction. Ignore repeated keys. The [roster scheduler](../../match-roster-overlay/contracts/events.md) governs verification retries and exhaustion. The event alone cannot confirm gameplay.

## Event: `matches.terminal_observed.v1`

- **Producer** — Authenticated FACEIT event intake.
- **Consumers** — Match and statistics modules.
- **Payload** — Required fields `event_key: string`, `faceit_match_id: string` and `event_type: string` with values `match_status_finished`, `match_status_cancelled` or `match_status_aborted`. Source time `source_timestamp_ms: integer | null`.
- **Delivery** — Deduplicate by receipt as above. Clean up rejected candidates. After confirmation, retain the lineup, preparation and publication. Statistics require no separate retries or failed-event queue.

## Channel: SQLite statistics work

The EBS processes due work after priority match verification. A worker can reclaim work after lease expiry. Player order is unrestricted. All fields below are required unless specified otherwise. Identifiers are opaque strings.

## Event: `stats.candidate_staged.v1`

- **Producer** — Match module after discovering a candidate lineup.
- **Consumers** — Statistics module and scheduler.
- **Payload** — `faceit_match_id: string`, `generation: integer`, `faceit_player_id: string` for each known player and `gameplay_started_at: null`.
- **Delivery** — Coalesce repeats of the same generation by match and player. A lineup change increments the generation. Retries and terminal failures belong to the player's work.

## Event: `stats.lineup_confirmed.v1`

- **Producer** — Verification of the first complete lineup during gameplay.
- **Consumers** — Statistics module and channel projection.
- **Payload** — `faceit_match_id: string`, `generation: integer`, `gameplay_started_at: integer` in Unix seconds, `map_pool_version: string`, `map_pool: array<{map_id: string, short_name: string}>`, `team_names: [string | null, string | null]` and ten roster rows with `faceit_player_id: string`, `team_position: 1 | 2`, `player_position: integer` and `nickname: string`.
- **Delivery** — Freeze the lineup, validate the candidate, update channel pointers and create missing work in one transaction. Repeated confirmations reuse the first. Retry the verification transaction after rollback. Handle collection failures per player.

## Event: `stats.player_work_claimed.v1`

- **Producer** — EBS scheduler.
- **Consumers** — History worker through the FACEIT port.
- **Payload** — `faceit_match_id: string`, `gameplay_started_at: integer | null`, `faceit_player_id: string`, `generation: integer`, `claim_token: string`, `claim_until_ms: integer`, `attempt_count: integer` and `progress: object | null` as defined in the [data model](../data-model.md#payloads).
- **Delivery** — Claim the row atomically. Make the request outside the transaction with a 15-second timeout. Require a current token, generation, start and lease before writing. Discard stale results.

## Event: `stats.player_work_settled.v1`

- **Producer** — History worker after a FACEIT response, a failure or recovery of an expired claim.
- **Consumers** — Scheduler and publication readiness check.
- **Payload** — Match key, start, player, generation and token from the claim. For `work_state: pending` include `next_due_at_ms: integer` and `progress: object | null`. For `work_state: done | dead_letter` include `outcome: object` as defined in the [data model](../data-model.md#payloads), including verified fields and contributing counts.
- **Delivery** — Ignore repeated results for settled claims. A successful intermediate step saves the checkpoint and resets the counter. A temporary failure schedules a retry. Permanent failure or exhausted attempts finalize the card with verified values intact.

## Event: `stats.snapshot_published.v1`

- **Producer** — Statistics module after ten final outcomes for the confirmed generation.
- **Consumers** — Availability projection and team read.
- **Payload** — `faceit_match_id: string`, `generation: integer`, `gameplay_started_at: integer` and `published_at_ms: integer`. Current pointers associate `twitch_channel_id: string`, `faceit_player_id: string` and `link_token: string` with the match.
- **Delivery** — Verify both teams of five and set the publication time if empty in one transaction. Rechecking after recovery is safe. Incomplete generations remain unavailable. No separate delivery queue is required.

## Idempotency & retry

The work key comprises the match, start and player. Candidates use a generation without a start. A lease lasts 60 seconds. Expiry counts as a failed attempt. Allow three attempts per step with delays of 5 and 30 seconds or a longer provider cooldown. Store the terminal `dead_letter` state in the same row. After the last current reference disappears, follow the [lifecycle rules](../data-model.md#lifecycle) for cleanup. Both new GET operations are idempotent reads without `Idempotency-Key`.

## Schema registry

The [FACEIT parser](../../../../backend/app/integrations/faceit/notifications.py) validates external messages. This document and the [data model](../data-model.md) define internal fields. Adding optional fields is compatible with v1. Changing required fields or their semantics requires a new version.
