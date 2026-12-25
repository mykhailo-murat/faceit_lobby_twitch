---
id: "T35"
title: "Bound abandoned observation recovery without blocking unrelated channels"
layer: "infra"
deps: ["T34"]
blocks: ["T36"]
acs: ["AC-01b", "AC-12b", "AC-13"]
files_hint: ["backend/app/matches/models.py", "backend/app/matches/scheduler.py", "backend/app/matches/work_repository.py", "backend/app/matches/verification_repository.py", "backend/app/matches/verification_policy.py", "backend/app/matches/read_repository.py", "backend/app/matches/intake_repository.py", "backend/tests/test_match_acceptance.py", "backend/tests/test_match_work_repository.py", "backend/tests/test_match_verification_policy.py", "backend/tests/test_match_roster_read.py", "backend/tests/test_migrations.py", "docs/features/match-roster-overlay/data-model.md", "docs/features/match-roster-overlay/sad.md", "docs/features/match-roster-overlay/adr/0005-schedule-bounded-match-verification-in-ebs.md", "docs/features/match-roster-overlay/verification.md", "docs/features/match-roster-overlay/migrations/", "backend/migrations/versions/"]
owner: "Backend Lead"
estimate: "8h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T35 — Bound abandoned observation recovery without blocking unrelated channels

## Place in the sequence

- **Blocked by:** T34 — Preserve confirmed player precedence during terminal journal races.
- **Blocks:** T36 — Resolve recovery uncertainty only with sufficient authoritative evidence.
- **Lane:** verification/intake recovery, serialized with overlapping follow-up tasks.

## Why (user story)

> **As a** Broadcaster
>
> **I want** the extension to follow the FACEIT profile linked to my Twitch channel automatically when I play a new match
>
> **So that** my viewers get the correct roster without manual match entry.
>
> — `spec.md §4, US-01, verbatim` · [source](../spec.md)

> **As a** Viewer
>
> **I want** the overlay to present confirmed match data associated with the Twitch channel I am watching
>
> **So that** other channels, incomplete rosters and untrusted notifications cannot mislead me.
>
> — `spec.md §4, US-07, verbatim` · [source](../spec.md)

Approved finding [R15](../_review/review-2026-12-23-r3.md). The current global recovery_pending check can leave otherwise eligible channels hidden indefinitely after an unconfirmed candidate reaches exhausted; no later webhook is guaranteed. Define explicit safe recovery disposition, scope and progress compatible with bounded candidate policy, per-player high-water, fixed grace, and independent active confirmations. Any unresolved membership must remain safe; do not infer it from webhook hints or simply clear all fences at exhaustion. Reconcile the current data-model/ADR/SAD recovery rule with AC-13.

## Inlined context

> 5. **Provider verification —** For a known candidate, check every five seconds up to fifteen minutes, ordinary preparation remaining hidden. Recheck active known matches every fifteen seconds; apply failure retries after five, ten and twenty seconds, then thirty-second recovery cadence for a previously active match. Limit to one concurrent match verification and thirty starts/minute; honor upstream cooldown. Candidate retries/observation remain bounded, and no new unknown match is inferred from player history. The first observed failure fixes the 60-second grace deadline. ADR [0005](adr/0005-schedule-bounded-match-verification-in-ebs.md).
>
> — `sad.md §4, Provider verification, verbatim` · [source](../sad.md)

> - Store match-wide terminal and valid-roster state, per-player selected match and last confirmed start high-water, and work/receipts with UTC due/failure timestamps. Apply independent player decisions in one short transaction per verification. A newer candidate only supersedes for a player with a strictly newer confirmed start; indeterminate ordering preserves the existing eligible selection. Terminal or structural invalidation never resets player high-water. A newer trusted response with invalid team structure instantly invalidates the match's affected roster; a missing member in a complete valid roster invalidates the removed player's eligibility only. An untrusted/mismatched detail response is a verification failure, distinct from an authenticated trustworthy contradiction. Full table/primary key/index design follows in `data-model`.
>
> — `sad.md §4, canonical state and precedence, verbatim` · [source](../sad.md)

> Replay still-current durable observations at their original observation time before releasing remaining abandoned claims and advancing their generations on process restart. Replayed eligible observations update player high-water, fence displaced identities and schedule immediate fresh confirmation while the recovered roster is hidden. Mark persisted overdue/abandoned eligible active rosters as requiring recheck before making them readable. Do not start a new grace period simply because of downtime. Successful eligible confirmation clears `requires_recheck`, prior interruption and consecutive failures. No distributed lease, message bus or permanent dead-letter table is needed for the accepted single-process scheduler. Exhausted candidate work is the retained disposition; active recovery uses the existing work row.
>
> — `data-model.md §Entities, Match verification work, verbatim` · [source](../data-model.md)

The approved review finding governs the correction; reconcile existing recovery documentation with the ACs. Read the [full SAD](../sad.md), [data model](../data-model.md), [ADR 0005](../adr/0005-schedule-bounded-match-verification-in-ebs.md) and [test plan](../test-plan.md) if a slice is insufficient.

## Owner decision

If an observation is entirely lost and the provider remains unavailable forever, restore rosters only where durable evidence proves independence. Keep otherwise uncertain rosters hidden and recheck the known match at a bounded emergency cadence. Ordinary verification exhaustion does not terminate emergency reconciliation.

## Data delta

Reconcile the semantics and lifecycle of `recovery_pending` and any per-match or per-player recovery state. Persist enough evidence to preserve selection and expiry across repeated restarts. Schema changes, if needed, include feature-local staged up/down migrations, Alembic revisions and migration-cycle coverage.

— `data-model.md §Entities, Player selection / Match verification work, abridged` · [source](../data-model.md)

## API contract

- `GET /api/v1/channels/{channel_id}/match-roster` → `200` authorized current state; do not return unrelated or invalidated roster. Viewer reads never initiate FACEIT calls.
- `POST /api/v1/matches/faceit/webhook` → `204` only after durable accepted disposition; duplicates remain idempotent; terminal evidence applies immediately.

— `contracts/openapi.yaml, getChannelRoster / receiveFaceitNotification, abridged` · [source](../contracts/openapi.yaml)

## Acceptance criteria

### AC-01b

> **Given** a match lifecycle notification has identified a candidate match, but FACEIT still reports preparations, its verification is temporarily unavailable, or its details are incomplete
>
> **When** a subsequent verification can be attempted within the defined retry budget
>
> **Then** the extension automatically rechecks the known match until FACEIT confirms gameplay and complete eligible details, a terminal outcome is confirmed, or the defined observation window or failure retry budget is exhausted. A successful confirmation that the match is still preparing is an ordinary pre-game state, with no temporary-unavailability status. Once the match becomes eligible, the corresponding desktop team icons or mobile team selectors are available. If required information remains unavailable or incomplete after the failure retry budget is exhausted, the unconfirmed roster remains hidden and temporary unavailability is reported; a later relevant notification may trigger another verification attempt. This does not require discovery of a match whose notifications were never received.
>
> — `spec.md §5, AC-01b, verbatim` · [source](../spec.md)

### AC-12b

> **Given** a current roster has already been confirmed and its channel association is still valid
>
> **When** a verification attempt cannot confirm the existing match because FACEIT is temporarily unavailable
>
> **Then** the last confirmed roster remains available for at most 60 seconds from the first unsuccessful attempt in the current interruption, with temporary unavailability indicated in the extension status. Repeated unsuccessful attempts do not extend this interval. If FACEIT confirms the current eligible roster again within the interval, regular display resumes. Otherwise all desktop team icons and open panels and mobile team selectors and open lists disappear at the deadline and become available again only after eligible current match data has been confirmed. A confirmed terminal notification, link change, superseding match or contradictory newer roster invalidates the previous roster without waiting for the deadline.
>
> — `spec.md §5, AC-12b, verbatim` · [source](../spec.md)

### AC-13

> **Given** a FACEIT profile is linked to multiple Twitch channels or separate profiles are linked to different channels
>
> **When** an eligible match is discovered or ends for a linked FACEIT Player ID
>
> **Then** every channel currently linked to a participant in that match receives its corresponding current match state, while channels linked to non-participants are unaffected. Every channel uses the same FACEIT team order for a given match and highlights its own linked player.
>
> — `spec.md §5, AC-13, verbatim` · [source](../spec.md)

## Checklist

- [x] Reproduce a lost candidate journal, four unsuccessful tries/exhaustion, no further webhook, and a fresh eligible verification for an unrelated active match; assert that unrelated roster is recoverable and a potentially displaced roster cannot reappear without sufficient evidence.
- [x] Implement and document a recoverable, bounded or safely scoped uncertainty policy in the scheduler, work/verification/read repositories, retaining provider admission, no viewer-triggered calls, candidate retry limits and original grace.
- [x] Add deterministic fake-clock and real SQLite/EBS coverage of exhausted recovery, repeated restarts, provider failure/recovery, independent channels, later legitimate notifications, and any persisted migration behavior.

## Edge cases

| Case | Behaviour |
|---|---|
| No later candidate event | An exhausted claim cannot leave independent freshly verified rosters globally suppressed forever. |
| Membership unknown or ambiguous | Retain safety for potentially affected selections and do not promote untrusted hints into authoritative membership. |
| Restart / cooldown / retry budget | Recovery progresses within the accepted admission and retry contract, without extending grace. |

## Definition of Done

- [x] SQLite/EBS tests prove that an exhausted abandoned claim cannot indefinitely hide independent freshly confirmed channels, while uncertain displaced selections remain safe, provider budgets remain bounded, and recovery survives repeat restart without requiring another webhook to restore unrelated channels.
- [x] Pin RED regression, GREEN, full relevant backend suite, Ruff and diff check.
- [x] Preserve prior ACs and record evidence before commit.

## Evidence

- RED: exhausted recovery returned no due claim; an independently fenced player's read returned no roster.
- GREEN: 45 focused repository/scheduler/API tests passed; the additional real EBS regression verified four failed attempts then recovery without a new notification. Legacy exhausted work resumes on startup.
- GATE: backend pytest 209 passed, 7 opt-in skipped (46.93 s); Ruff and diff check passed. Docker unavailable; real SQLite/EBS integration passed.
