---
id: "T33"
title: "Recover unpublished match supersession after restart"
layer: "infra"
deps: ["T31", "T32"]
blocks: ["T34"]
acs: ["AC-07b", "AC-12b"]
files_hint: ["backend/app/matches/models.py", "backend/app/matches/scheduler.py", "backend/app/matches/work_repository.py", "backend/app/matches/verification_repository.py", "backend/app/matches/read_repository.py", "backend/app/matches/intake_repository.py", "backend/tests/test_match_acceptance.py", "backend/tests/test_migrations.py", "docs/features/match-roster-overlay/data-model.md", "backend/migrations/versions/0009_record_pending_match_observation.py", "docs/features/match-roster-overlay/migrations/07_record_pending_match_observation.up.sql", "docs/features/match-roster-overlay/migrations/07_record_pending_match_observation.down.sql", "docs/features/match-roster-overlay/adr/0005-schedule-bounded-match-verification-in-ebs.md", "docs/features/match-roster-overlay/sad.md", "docs/features/match-roster-overlay/verification.md"]
owner: "Backend Lead"
estimate: "6h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T33 — Recover unpublished match supersession after restart

## Why (user story)

R12: After a restart, an unpersisted confirmation of a new match loses the evidence needed to suppress the previous roster. [Review](../_review/review-2026-12-23-r2.md).

## Acceptance criteria

AC-07b, AC-12b — [spec.md §5](../spec.md).

## Edge cases

Completion failure, ambiguous commit, repeated restarts, terminal fence, lost observation and independent channels.

## Definition of Done

- [x] A confirmed superseding outcome survives publication failure and restart, never re-exposes the displaced roster, preserves unrelated channels and original observation time, and obtains fresh eligibility on recovery.
- [x] RED, GREEN and GATE results saved and verified.

## Evidence

- RED: both restart scenarios returned the previously displaced `m` roster for the affected channel.
- GREEN: durable journal replay and unknown-observation recovery passed the API regressions, including a terminal result immediately after restart and independent unaffected channels when the observation is available.
- GATE: 204 backend tests passed, 7 opt-in skipped; 73 frontend tests passed, 3 opt-in skipped. Ruff, ESLint, frontend production build, offline backend wheel and diff check passed. Docker unavailable under auto integration policy; real SQLite/EBS integration passed.
