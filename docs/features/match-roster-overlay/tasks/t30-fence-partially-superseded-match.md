---
id: "T30"
title: "Prevent partially superseded matches from reclaiming players"
layer: "infra"
deps: ["T28"]
blocks: []
acs: ["AC-07", "AC-07b"]
files_hint: ["backend/app/matches/verification_repository.py", "backend/app/matches/models.py", "backend/app/matches/read_repository.py", "backend/tests/test_match_verification_repository.py", "backend/tests/test_match_acceptance.py", "backend/tests/test_match_roster_read.py", "backend/tests/test_migrations.py", "docs/features/match-roster-overlay/data-model.md"]
owner: "Backend Lead"
estimate: "6h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T30 — Prevent partially superseded matches from reclaiming players

## Place in the sequence

- Blocked by: T28.
- Blocks: independent re-review.

## Why (user story)

Approved finding [R10](../_review/review-2026-12-23.md).

Old match A starts at 42, newer match B starts at 43 with five shared participants, and A remains scheduled for its other participants. A subsequent trusted result for the same A reporting start 44 causes shared players to return to A. AC-07b forbids restoration by a later older-match verification result.

## Inlined context

`verification_repository.py:21-32,62-70,119-148`; `test_match_verification_repository.py:119-132`; `data-model.md:154`; test plan RO-17–RO-19. Use actual repositories to pin the observed selection transition. Preserve a durable per-player match identity fence without preventing A's ongoing verification for unaffected players. Retain current selection semantics and reliable start high-water for genuinely new candidates.

## Data delta

If a durable schema change is needed, update the data model and stage/promote migrations, including upgrade, rollback, and existing-data behavior.

## API contract

Preserve the accepted OpenAPI and events contracts. Update relevant artifacts if the implementation requires a contract change.

## Acceptance criteria

### AC-07

> **Given** a linked profile has a confirmed terminal outcome for a previous match or a distinct confirmed current match
>
> **When** a duplicate or late match lifecycle notification for the previous match arrives
>
> **Then** the extension keeps the previous match cleared and preserves any distinct confirmed current match. An ended or superseded match cannot become current again because of an older notification.

— `spec.md §5, AC-07, verbatim` · [source](../spec.md)

### AC-07b

> **Given** a linked profile has one confirmed current match and FACEIT subsequently confirms a distinct eligible match involving that profile with a later gameplay start time
>
> **When** the newer confirmed match becomes eligible while the older match has no confirmed terminal outcome
>
> **Then** the extension replaces the older match with the newer one and clears any open desktop panel or mobile player list for the older match. Both new desktop team icons and mobile team selectors are available with their lists closed. Later notifications or verification results for the older match do not restore it or clear the newer match. When the source does not establish that a candidate is newer, the previously confirmed current match remains selected while it is eligible. A distinct candidate with an equal, earlier or indeterminate gameplay start cannot replace the player's latest confirmed match even after that prior match loses eligibility or terminates. Retain the player's latest confirmed start for subsequent comparisons. A fresh eligible confirmation of the same latest match can restore its roster while the match is nonterminal and remains the latest confirmed selection.

— `spec.md §5, AC-07b, verbatim` · [source](../spec.md)

## Checklist

- [x] Reproduce the finding through the normal repository or API entry point with a failing regression test.
- [x] Implement the correction and make the focused regression tests pass.
- [x] Run applicable full backend and frontend regression gates and record evidence.

## Edge cases

- Partial and full supersession, revised timestamps for already-known matches, repeated late notification/result, restart, terminal newer match and same-latest recovery.
- Reproduce against actual SQLite repositories and assert authorized channel snapshots for the shared and unaffected players.

## Definition of Done

- [x] A recheck of a known older match cannot reclaim any already-superseded player even if its start timestamp is revised upward. Unaffected participants retain the old match, same-latest recovery works, and the fence survives restart.
- [x] Focused and applicable full regression gates are green.

## Evidence

- RED: authorized API after restart returned old match `m` instead of `new`.
- GREEN: 24 focused repository, API, migration and metadata tests passed.
- GATE: 188 backend tests passed, 7 skipped; 72 frontend tests passed, 3 paced tests skipped. Ruff, ESLint, backend wheel and frontend production build passed. The backend gate passed on an isolated rerun after a concurrent-suite latency failure. Docker daemon unavailable (integration tier NON-red); local SQLite/EBS integration passed.
