---
id: "T32"
title: "Fence reliably older matches discovered after the latest selection"
layer: "infra"
deps: ["T30"]
acs: ["AC-07", "AC-07b"]
files_hint: ["backend/app/matches/verification_repository.py", "backend/tests/test_match_acceptance.py", "backend/tests/test_migrations.py", "docs/features/match-roster-overlay/data-model.md"]
owner: "Backend Lead"
estimate: "6h"
context_budget: "M"
status: "todo"
step: "—"
---

# T32 — Fence reliably older matches discovered after the latest selection

## Why (user story)

R13: пізно виявлений старий матч зі стартом 42 повертає спільного гравця після повторного підтвердження зі стартом 44. [Review](../_review/review-2026-12-23-r2.md).

## Acceptance criteria

AC-07, AC-07b — [spec.md §5](../spec.md).

## Edge cases

Строго менший та однаковий час старту, повторні підтвердження, незалежні учасники, міграція існуючих записів.

## Definition of Done

- [ ] Late discovery of a strictly older eligible match permanently fences its identity for affected players; equal-start candidates remain indeterminate, unaffected participants keep their roster, and legacy rows are reconciled.
- [ ] RED, GREEN, GATE збережено та перевірено.
