---
id: "T34"
title: "Preserve confirmed player precedence during terminal journal races"
layer: "infra"
deps: ["T33"]
blocks: ["T35"]
acs: ["AC-07", "AC-07b", "AC-12b"]
files_hint: ["backend/app/matches/intake_repository.py", "backend/app/matches/verification_repository.py", "backend/app/matches/read_repository.py", "backend/app/matches/scheduler.py", "backend/tests/test_match_acceptance.py", "backend/tests/test_match_intake_repository.py", "backend/tests/test_match_verification_repository.py", "docs/features/match-roster-overlay/data-model.md", "docs/features/match-roster-overlay/sad.md", "docs/features/match-roster-overlay/adr/0005-schedule-bounded-match-verification-in-ebs.md", "docs/features/match-roster-overlay/verification.md", "backend/app/matches/precedence.py", "backend/app/matches/observation.py"]
owner: "Backend Lead"
estimate: "6h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T34 — Preserve confirmed player precedence during terminal journal races

## Place in the sequence

- **Blocked by:** T33 — Recover unpublished match supersession after restart.
- **Blocks:** T35 — Bound abandoned observation recovery without blocking unrelated channels.
- **Lane:** verification/intake recovery, serialized with overlapping follow-up tasks.

## Why (user story)

> **As a** Viewer
>
> **I want** the roster overlay to reflect match completion or cancellation
>
> **So that** I do not mistake players from a previous match for live participants.
>
> — `spec.md §4, US-05, verbatim` · [source](../spec.md)

> **As a** Viewer
>
> **I want** the overlay to present confirmed match data associated with the Twitch channel I am watching
>
> **So that** other channels, incomplete rosters and untrusted notifications cannot mislead me.
>
> — `spec.md §4, US-07, verbatim` · [source](../spec.md)

Approved finding [R14](../_review/review-2026-12-23-r3.md). When an eligible observation for a newer match has already been journaled, terminal intake must retain the verified per-player high-water before discarding its claim. The new match becomes terminal immediately and its roster is never exposed. Shared participants cannot return to the displaced match, while participants known only to belong to the older match retain their own eligible roster.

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

## Data delta

Use existing `player_match_selections`, `superseded_player_matches`, and the current-generation `pending_observation`. Keep the precedence update, terminal tombstone, receipt, work-generation fence and journal cleanup atomic. If implementation needs schema changes, include staged/live migrations and upgrade/downgrade tests.

— `data-model.md §Entities, Player selection / Match verification work, abridged` · [source](../data-model.md)

## API contract

- `GET /api/v1/channels/{channel_id}/match-roster` → `200` authorized current state; do not return unrelated or invalidated roster. Viewer reads never initiate FACEIT calls.
- `POST /api/v1/matches/faceit/webhook` → `204` only after durable accepted disposition; duplicates remain idempotent; terminal evidence applies immediately.

— `contracts/openapi.yaml, getChannelRoster / receiveFaceitNotification, abridged` · [source](../contracts/openapi.yaml)

## Acceptance criteria

### AC-07

> **Given** a linked profile has a confirmed terminal outcome for a previous match or a distinct confirmed current match
>
> **When** a duplicate or late match lifecycle notification for the previous match arrives
>
> **Then** the extension keeps the previous match cleared and preserves any distinct confirmed current match. An ended or superseded match cannot become current again because of an older notification.
>
> — `spec.md §5, AC-07, verbatim` · [source](../spec.md)

### AC-07b

> **Given** a linked profile has one confirmed current match and FACEIT subsequently confirms a distinct eligible match involving that profile with a later gameplay start time
>
> **When** the newer confirmed match becomes eligible while the older match has no confirmed terminal outcome
>
> **Then** the extension replaces the older match with the newer one and clears any open desktop panel or mobile player list for the older match. Both new desktop team icons and mobile team selectors are available with their lists closed. Later notifications or verification results for the older match do not restore it or clear the newer match. When the source does not establish that a candidate is newer, the previously confirmed current match remains selected while it is eligible. A distinct candidate with an equal, earlier or indeterminate gameplay start cannot replace the player's latest confirmed match even after that prior match loses eligibility or terminates. Retain the player's latest confirmed start for subsequent comparisons. A fresh eligible confirmation of the same latest match can restore its roster while the match is nonterminal and remains the latest confirmed selection.
>
> — `spec.md §5, AC-07b, verbatim` · [source](../spec.md)

### AC-12b

> **Given** a current roster has already been confirmed and its channel association is still valid
>
> **When** a verification attempt cannot confirm the existing match because FACEIT is temporarily unavailable
>
> **Then** the last confirmed roster remains available for at most 60 seconds from the first unsuccessful attempt in the current interruption, with temporary unavailability indicated in the extension status. Repeated unsuccessful attempts do not extend this interval. If FACEIT confirms the current eligible roster again within the interval, regular display resumes. Otherwise all desktop team icons and open panels and mobile team selectors and open lists disappear at the deadline and become available again only after eligible current match data has been confirmed. A confirmed terminal notification, link change, superseding match or contradictory newer roster invalidates the previous roster without waiting for the deadline.
>
> — `spec.md §5, AC-12b, verbatim` · [source](../spec.md)

## Checklist

- [x] Add a failing API acceptance regression with m=start42, new=start43 sharing player A only; pause/fail publication after journal commit, accept a terminal callback for new, and read both channels before and after restart.
- [x] Update intake/verification repositories so an already-authoritative, current-generation observation contributes to high-water exactly once before terminal disposition; prevent stale, duplicate, untrusted or rejected claims from altering selection.
- [x] Exercise durable acknowledged terminal behavior, commit failure/retry, duplicate terminal callback, stale generation, and teardown/restart; update data-model/SAD/ADR and evidence where relevant.

## Edge cases

| Case | Behaviour |
|---|---|
| Terminal callback before journal commit | No obsolete claim publishes a roster after terminal; safely reconcile any authoritative observed precedence using appropriate generation ordering. |
| Terminal after durable eligible result | The shared player's old roster remains hidden and the new terminal roster is hidden; unrelated channel stays available. |
| Duplicate / ambiguous commit / restart | High-water and terminal disposition survive without reapplying a stale result. |

## Definition of Done

- [x] A real EBS regression proves that terminal intake during failed publication preserves all confirmed supersession, never publishes the terminal match, preserves unrelated channels and remains correct across duplicate delivery and restart.
- [x] Pin RED regression, GREEN, full relevant backend suite, Ruff and diff check.
- [x] Preserve prior ACs and record evidence before commit.

## Evidence

- RED: the authorized read returned match m after the newer match terminal callback instead of no roster.
- GREEN: 29 focused tests passed; the API regression covers journal publication failure, duplicate terminal callback, unrelated player and restart with a revised old start.
- GATE: backend pytest 205 passed, 7 opt-in skipped (54.16 s); Ruff and diff check passed. Docker unavailable; real SQLite/EBS integration passed.
