---
id: "T37"
title: "Keep equal-start full-overlap candidates eligible for later verification"
layer: "infra"
deps: ["T32", "T36"]
blocks: ["T38"]
acs: ["AC-01b", "AC-07b"]
files_hint: ["backend/app/matches/verification_repository.py", "backend/app/matches/intake_repository.py", "backend/app/matches/work_repository.py", "backend/app/matches/verification_policy.py", "backend/app/matches/read_repository.py", "backend/tests/test_match_acceptance.py", "backend/tests/test_match_verification_repository.py", "backend/tests/test_match_intake_repository.py", "backend/tests/test_match_work_repository.py", "docs/features/match-roster-overlay/data-model.md", "docs/features/match-roster-overlay/sad.md", "docs/features/match-roster-overlay/adr/0005-schedule-bounded-match-verification-in-ebs.md", "docs/features/match-roster-overlay/verification.md", "backend/app/matches/precedence.py", "docs/features/match-roster-overlay/adr/0004-store-canonical-match-and-player-selection-state.md"]
owner: "Backend Lead"
estimate: "5h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T37 — Keep equal-start full-overlap candidates eligible for later verification

## Place in the sequence

- **Blocked by:** T32 — Fence reliably older matches discovered after the latest selection, T36 — Resolve recovery uncertainty only with sufficient authoritative evidence.
- **Blocks:** Independent re-review.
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
> **I want** the roster overlay to reflect match completion or cancellation
>
> **So that** I do not mistake players from a previous match for live participants.
>
> — `spec.md §4, US-05, verbatim` · [source](../spec.md)

Approved finding [R17](../_review/review-2026-12-23-r3.md). Equal reliable start values establish no newer ordering and must not generate a permanent per-player supersession fence. Full roster overlap currently leads to stopped_superseded despite no player-specific fence, making subsequent relevant events ineffective. Preserve the current selection while indeterminate, permit bounded re-observation following genuinely later relevant evidence, and preserve permanent fences for strictly older or actually displaced identities.

## Inlined context

> 5. **Provider verification —** For a known candidate, check every five seconds up to fifteen minutes, ordinary preparation remaining hidden. Recheck active known matches every fifteen seconds; apply failure retries after five, ten and twenty seconds, then thirty-second recovery cadence for a previously active match. Limit to one concurrent match verification and thirty starts/minute; honor upstream cooldown. Candidate retries/observation remain bounded, and no new unknown match is inferred from player history. The first observed failure fixes the 60-second grace deadline. ADR [0005](adr/0005-schedule-bounded-match-verification-in-ebs.md).
>
> — `sad.md §4, Provider verification, verbatim` · [source](../sad.md)

> - Store match-wide terminal and valid-roster state, per-player selected match and last confirmed start high-water, and work/receipts with UTC due/failure timestamps. Apply independent player decisions in one short transaction per verification. A newer candidate only supersedes for a player with a strictly newer confirmed start; indeterminate ordering preserves the existing eligible selection. Terminal or structural invalidation never resets player high-water. A newer trusted response with invalid team structure instantly invalidates the match's affected roster; a missing member in a complete valid roster invalidates the removed player's eligibility only. An untrusted/mismatched detail response is a verification failure, distinct from an authenticated trustworthy contradiction. Full table/primary key/index design follows in `data-model`.
>
> — `sad.md §4, canonical state and precedence, verbatim` · [source](../sad.md)

> When selection advances, record the displaced match and player in the same transaction. This pair permanently excludes that match from future selection and candidate attribution for that player, even if a later response revises its source start. Verification continues normally for other participants. Even when a strictly older eligible match is discovered after the latest selection, record its obsolete identity per player. An equal start is indeterminate and does not create a new fence. Migration 0007 backfills distinct non-latest memberships present in persisted canonical rosters; migration 0008 reconciles strictly older persisted memberships created subsequently and retains existing fences. Membership history already removed before upgrade cannot be reconstructed.
>
> — `data-model.md §Entities, Superseded player match, verbatim` · [source](../data-model.md)

The approved review finding governs the correction; reconcile existing recovery documentation with the ACs. Read the [full SAD](../sad.md), [data model](../data-model.md), [ADR 0005](../adr/0005-schedule-bounded-match-verification-in-ebs.md) and [test plan](../test-plan.md) if a slice is insufficient.

## Data delta

Preserve existing high-water and per-player fence records. Distinguish indeterminate candidate work disposition from permanent supersession using the work state and, if needed, a compatible schema/migration with existing-data tests.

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

### AC-07b

> **Given** a linked profile has one confirmed current match and FACEIT subsequently confirms a distinct eligible match involving that profile with a later gameplay start time
>
> **When** the newer confirmed match becomes eligible while the older match has no confirmed terminal outcome
>
> **Then** the extension replaces the older match with the newer one and clears any open desktop panel or mobile player list for the older match. Both new desktop team icons and mobile team selectors are available with their lists closed. Later notifications or verification results for the older match do not restore it or clear the newer match. When the source does not establish that a candidate is newer, the previously confirmed current match remains selected while it is eligible. A distinct candidate with an equal, earlier or indeterminate gameplay start cannot replace the player's latest confirmed match even after that prior match loses eligibility or terminates. Retain the player's latest confirmed start for subsequent comparisons. A fresh eligible confirmation of the same latest match can restore its roster while the match is nonterminal and remains the latest confirmed selection.
>
> — `spec.md §5, AC-07b, verbatim` · [source](../spec.md)

## Checklist

- [x] Add real SQLite/EBS regression with ten shared members, equal confirmed start, later relevant event and strictly newer revised start. Assert the incumbent remains selected until the trustworthy newer result arrives.
- [x] Update completion and intake work disposition to distinguish equal-start candidates from genuinely superseded identities, including bounded re-opening and duplicate handling.
- [x] Test full and partial overlap, still-equal or strictly older correction, terminal candidate, duplicate event, restart and genuine later evidence. Update the data-model and verification evidence.

## Edge cases

| Case | Behaviour |
|---|---|
| Equal start and complete overlap | Keep the current selection without permanently stopping indeterminate work from later relevant rechecks. |
| Later genuinely newer reliable start | Advance only eligible corresponding players; retain prior high-water and fences. |
| Strictly older or already displaced identity | No corrected timestamp or later notification can restore the permanently obsolete selection. |

## Definition of Done

- [x] A full-overlap equal-start candidate remains unselected without permanent supersession and can be reverified on a later relevant event; strictly newer trusted evidence can advance it, while duplicate, terminal and genuinely older identities remain fenced across restart.
- [x] Pin RED regression, GREEN, full relevant backend suite, Ruff and diff check.
- [x] Preserve prior ACs and record evidence before commit.

## Evidence

- RED: the fully overlapping equal-start candidate stopped permanently; later relevant event never reopened it and the API continued to return the incumbent.
- GREEN: 53 focused repository and API tests passed. Additional controls in the final suite cover a strictly older fully fenced candidate and terminal candidate remaining stopped, ordinary retry exhaustion, legacy unfenced stopped rows, duplicates and restart.
- GATE: backend pytest 216 passed, 7 opt-in skipped (57.42 s); frontend Vitest 73 passed, 3 opt-in skipped (90.41 s), Ruff, ESLint, TypeScript/Vite, offline backend wheel and diff check passed. Docker unavailable; real SQLite/EBS integration passed.
