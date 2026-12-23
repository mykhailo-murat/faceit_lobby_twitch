---
id: "T36"
title: "Resolve recovery uncertainty only with sufficient authoritative evidence"
layer: "infra"
deps: ["T35"]
blocks: ["T37"]
acs: ["AC-07b", "AC-11", "AC-12b"]
files_hint: ["backend/app/integrations/faceit/match_details.py", "backend/app/matches/verification_repository.py", "backend/app/matches/read_repository.py", "backend/app/matches/work_repository.py", "backend/app/matches/scheduler.py", "backend/tests/test_match_details.py", "backend/tests/test_match_acceptance.py", "backend/tests/test_match_verification_repository.py", "backend/tests/test_match_roster_read.py", "docs/features/match-roster-overlay/data-model.md", "docs/features/match-roster-overlay/sad.md", "docs/features/match-roster-overlay/adr/0005-schedule-bounded-match-verification-in-ebs.md", "docs/features/match-roster-overlay/verification.md", "backend/app/matches/intake_repository.py", "backend/app/matches/precedence.py", "docs/features/match-roster-overlay/adr/0004-store-canonical-match-and-player-selection-state.md"]
owner: "Backend Lead"
estimate: "5h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T36 — Resolve recovery uncertainty only with sufficient authoritative evidence

## Place in the sequence

- **Blocked by:** T35 — Bound abandoned observation recovery without blocking unrelated channels.
- **Blocks:** T37 — Keep equal-start full-overlap candidates eligible for later verification.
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

Approved finding [R16](../_review/review-2026-12-23-r3.md). A non-unsuccessful outcome does not necessarily establish participant identity or precedence: contradictory details may contain zero or partial participant IDs and membership_complete=False. A preparing response may lack the facts needed to reconcile a lost earlier eligible observation. Apply T35 recovery semantics to clear uncertainty only when authoritative membership, ordering or other terminal/supersession evidence is sufficient for the selections at issue.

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

Retain the recovery state introduced or reconciled in T35. Apply the existing authoritative candidate-membership and per-player precedence rules; never treat incomplete or untrusted participant hints as sufficient. Update persisted semantics and migration coverage if a schema change is required.

— `data-model.md §Entities, Player selection / Match verification work, abridged` · [source](../data-model.md)

## API contract

- `GET /api/v1/channels/{channel_id}/match-roster` → `200` authorized current state; do not return unrelated or invalidated roster. Viewer reads never initiate FACEIT calls.
- `POST /api/v1/matches/faceit/webhook` → `204` only after durable accepted disposition; duplicates remain idempotent; terminal evidence applies immediately.

— `contracts/openapi.yaml, getChannelRoster / receiveFaceitNotification, abridged` · [source](../contracts/openapi.yaml)

## Acceptance criteria

### AC-07b

> **Given** a linked profile has one confirmed current match and FACEIT subsequently confirms a distinct eligible match involving that profile with a later gameplay start time
>
> **When** the newer confirmed match becomes eligible while the older match has no confirmed terminal outcome
>
> **Then** the extension replaces the older match with the newer one and clears any open desktop panel or mobile player list for the older match. Both new desktop team icons and mobile team selectors are available with their lists closed. Later notifications or verification results for the older match do not restore it or clear the newer match. When the source does not establish that a candidate is newer, the previously confirmed current match remains selected while it is eligible. A distinct candidate with an equal, earlier or indeterminate gameplay start cannot replace the player's latest confirmed match even after that prior match loses eligibility or terminates. Retain the player's latest confirmed start for subsequent comparisons. A fresh eligible confirmation of the same latest match can restore its roster while the match is nonterminal and remains the latest confirmed selection.
>
> — `spec.md §5, AC-07b, verbatim` · [source](../spec.md)

### AC-11

> **Given** a discovered match has missing nicknames, duplicate player identities, incorrect team sizes, or does not contain the linked FACEIT Player ID
>
> **When** the match details are evaluated for display in the channel
>
> **Then** no desktop team icons or panels and no mobile team selectors or player lists for that match are available in that channel until the two teams and membership are confirmed. A newer trustworthy successful response that contradicts the previously confirmed roster by reporting invalid team sizes, duplicate or missing player identities, missing or empty nicknames, or absence of the linked player invalidates that roster for the affected channel immediately. This authoritative contradiction is distinct from an unsuccessful or untrusted retrieval in AC-12b. Hide its desktop and mobile roster controls and lists until eligible details are confirmed again. Viewers see no fabricated or partial player list.
>
> — `spec.md §5, AC-11, verbatim` · [source](../spec.md)

### AC-12b

> **Given** a current roster has already been confirmed and its channel association is still valid
>
> **When** a verification attempt cannot confirm the existing match because FACEIT is temporarily unavailable
>
> **Then** the last confirmed roster remains available for at most 60 seconds from the first unsuccessful attempt in the current interruption, with temporary unavailability indicated in the extension status. Repeated unsuccessful attempts do not extend this interval. If FACEIT confirms the current eligible roster again within the interval, regular display resumes. Otherwise all desktop team icons and open panels and mobile team selectors and open lists disappear at the deadline and become available again only after eligible current match data has been confirmed. A confirmed terminal notification, link change, superseding match or contradictory newer roster invalidates the previous roster without waiting for the deadline.
>
> — `spec.md §5, AC-12b, verbatim` · [source](../spec.md)

## Checklist

- [x] Pin a lost confirmed newer result followed on restart by contradictory details with no participants and then partial details; assert the displaced older roster does not reappear.
- [x] Make the verification completion/recovery decision depend on sufficient evidence for affected membership and precedence, while preserving immediate invalidation of an actively contradicted roster and T35 isolation guarantees.
- [x] Exercise incomplete preparation, contradictory full/partial membership, unsuccessful responses, terminal dispositions and later eligible recovery, including restarts and unaffected channels.

## Edge cases

| Case | Behaviour |
|---|---|
| Contradictory with membership_complete=False | Does not resolve unknown prior membership or allow a displaced roster to return. |
| Preparing or contradictory with sufficient facts | Reconcile only the player-specific uncertainty actually resolved; retain relevant safety guards. |
| Fresh eligible or authoritative terminal result | Apply current precedence/terminal rules and resolve appropriate recovery state without resetting prior grace. |

## Definition of Done

- [x] Regression tests demonstrate that incomplete recovery responses cannot re-expose displaced rosters, enough authoritative evidence restores only appropriate eligible selections, and unrelated channels, restart safety and original grace remain correct.
- [x] Pin RED regression, GREEN, full relevant backend suite, Ruff and diff check.
- [x] Preserve prior ACs and record evidence before commit.

## Evidence

- RED: partial contradictory response and bare terminal notification both restored the displaced old roster.
- GREEN: 51 focused tests passed. Added recovery-only terminal checks, complete participant/start evidence, persistent unknown disposition across restart, and no terminal roster publication; terminal details retain their terminal classification.
- GATE: backend pytest 212 passed, 7 opt-in skipped (51.30 s); Ruff and diff check passed. Docker unavailable; real SQLite/EBS integration passed.
