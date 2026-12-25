---
id: "T32"
title: "Fence reliably older matches discovered after the latest selection"
layer: "infra"
deps: ["T30"]
blocks: ["T33", "T37"]
acs: ["AC-07", "AC-07b"]
files_hint: ["backend/app/matches/verification_repository.py", "backend/tests/test_match_acceptance.py", "backend/tests/test_migrations.py", "docs/features/match-roster-overlay/data-model.md", "backend/migrations/versions/0008_backfill_late_older_match_fences.py", "docs/features/match-roster-overlay/migrations/06_backfill_late_older_match_fences.up.sql", "docs/features/match-roster-overlay/migrations/06_backfill_late_older_match_fences.down.sql"]
owner: "Backend Lead"
estimate: "6h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T32 — Fence reliably older matches discovered after the latest selection

## Why (user story)

R13: A late-discovered older match with start time 42 regains a shared player after reconfirmation with start time 44. [Review](../_review/review-2026-12-23-r2.md).

## Acceptance criteria

AC-07, AC-07b — [spec.md §5](../spec.md).

## Edge cases

Strictly earlier and equal start times, repeated confirmations, independent participants and migration of existing records.

## Definition of Done

- [x] Late discovery of a strictly older eligible match permanently fences its identity for affected players; equal-start candidates remain indeterminate, unaffected participants keep their roster, and legacy rows are reconciled.
- [x] RED, GREEN and GATE results saved and verified.

## Evidence

- RED: API returned `old` instead of `new` for the strictly older match; migration returned no fence.
- GREEN: 24 acceptance, repository and migration tests passed, including an equal-start control.
- GATE: 199 backend tests passed, 7 opt-in skipped; Ruff and diff check passed. Docker unavailable under auto integration policy; real SQLite/EBS tests passed.
