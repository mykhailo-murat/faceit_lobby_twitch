---
id: "T33"
title: "Recover unpublished match supersession after restart"
layer: "infra"
deps: ["T31", "T32"]
acs: ["AC-07b", "AC-12b"]
files_hint: ["backend/app/matches/models.py", "backend/app/matches/scheduler.py", "backend/app/matches/work_repository.py", "backend/app/matches/verification_repository.py", "backend/app/matches/read_repository.py", "backend/app/matches/intake_repository.py", "backend/tests/test_match_acceptance.py", "backend/tests/test_migrations.py", "docs/features/match-roster-overlay/data-model.md"]
owner: "Backend Lead"
estimate: "6h"
context_budget: "M"
status: "todo"
step: "—"
---

# T33 — Recover unpublished match supersession after restart

## Why (user story)

R12: незбережене підтвердження нового матчу після перезапуску втрачає дані для блокування попереднього ростеру. [Review](../_review/review-2026-12-23-r2.md).

## Acceptance criteria

AC-07b, AC-12b — [spec.md §5](../spec.md).

## Edge cases

Помилка завершення, неоднозначний commit, повторний перезапуск, terminal fence, втрачене спостереження, незалежні канали.

## Definition of Done

- [ ] A confirmed superseding outcome survives publication failure and restart, never re-exposes the displaced roster, preserves unrelated channels and original observation time, and obtains fresh eligibility on recovery.
- [ ] RED, GREEN, GATE збережено та перевірено.
