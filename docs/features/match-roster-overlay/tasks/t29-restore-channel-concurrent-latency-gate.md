---
id: "T29"
title: "Diagnose and restore concurrent channel configuration latency gate"
layer: "infra"
deps: ["T20"]
blocks: ["T21", "T22", "T23", "T24", "T25", "T27"]
acs: ["AC-08"]
files_hint: ["backend/app/channels/repository.py", "backend/app/db.py", "backend/tests/test_channel_performance.py", "docs/features/match-roster-overlay/verification.md", "backend/app/matches/work_repository.py", "backend/tests/test_match_work_repository.py"]
owner: "Backend Lead"
estimate: "5h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T29 — Diagnose and restore concurrent channel configuration latency gate

## Place in the sequence

- Blocked by: T20.
- Blocks: T21, T22, T23, T24, T25, T27.

## Why (user story)

Approved finding [R9](../_review/review-2026-12-22.md) from the independent review.

The required full backend suite failed twice in the existing ten-channel latency test: unlink p95 870.1 ms with frontend tests running and save p95 500.7 ms when backend ran alone. Both exceed 500 ms. Association correctness assertions passed, and the cause and pre-change baseline remain unconfirmed.

## Inlined context

`backend/tests/test_channel_performance.py:106`; `backend/app/channels/repository.py:31-49`; `backend/app/db.py:24-28`; `docs/features/channel-faceit-link/spec.md:285`.

Reproduce against baseline and current code, isolate SQLite contention and environment variance, and correct the cause as warranted. Keep the existing 500 ms requirement and ensure full regression suites pass with separate timing runs.

Use the existing module boundaries, accepted ADRs, and shared components/tokens. Re-read the cited source artifact where more detail or a contract change is needed.

## Data delta

No planned DB changes.

## API contract

Preserve the accepted OpenAPI and events contracts; implement the cited behavior through the normal entry points.

## Acceptance criteria

### AC-08

> **Given** a Broadcaster's channel link refers to a profile with a current match
>
> **When** the Broadcaster replaces or unlinks the saved profile
>
> **Then** viewers of that channel stop receiving the prior profile's roster and any open desktop or mobile list showing it is cleared, including after subsequent notifications for the old profile. If the new linked profile has a known current match, its desktop team icons and mobile team selectors become available with their lists closed. Other channels linked to either profile retain their own associations.

— `spec.md §5, AC-08, verbatim` · [source](../spec.md)

## Checklist

- [ ] Reproduce against baseline and current code, isolate SQLite contention and environment variance, and correct the cause as warranted. Keep the existing 500 ms requirement and ensure full regression suites pass with separate timing runs.
- [ ] Reproduce the issue through its normal entry point, then make the regression test pass.
- [ ] Run the relevant repository tests, lint and build gates.

## Edge cases

The required full backend suite failed twice in the existing ten-channel latency test: unlink p95 870.1 ms with frontend tests running and save p95 500.7 ms when backend ran alone. Both exceed 500 ms. Association correctness assertions passed, and the cause and pre-change baseline remain unconfirmed.

## Definition of Done

- [ ] Diagnose and document baseline/current performance, preserve correct channel mutation semantics, and demonstrate the existing 500 ms p95 test passing for read, save, replace and unlink under the intended workload; full backend suite, including the previously red gate, is green.
- [ ] Focused and applicable full regression gates are green.
