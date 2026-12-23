---
id: "T31"
title: "Enforce roster freshness when verification completion writes fail"
layer: "app"
deps: ["T28"]
blocks: []
acs: ["AC-06", "AC-11", "AC-12b"]
files_hint: ["backend/app/matches/scheduler.py", "backend/app/matches/read_repository.py", "backend/app/matches/roster_service.py", "backend/app/matches/routes.py", "backend/app/matches/verification_repository.py", "backend/tests/test_match_scheduler.py", "backend/tests/test_match_roster_api.py", "backend/tests/test_match_acceptance.py", "extension/src/viewer/Viewer.acceptance.test.tsx"]
owner: "Backend Lead"
estimate: "7h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T31 — Enforce roster freshness when verification completion writes fail

## Place in the sequence

- Blocked by: T28.
- Blocks: independent re-review.

## Why (user story)

Approved finding [R11](../_review/review-2026-12-23.md).

An unavailable result observed at 15,102 ms remains pending after SQLite completion writes fail. Reads still return the last healthy roster at 75,103 ms even though 60,001 ms have elapsed. Authoritative terminal or contradictory results can also wait unpublished indefinitely.

## Inlined context

`scheduler.py:72-75,108-124`; `read_repository.py:106-117`; test plan RO-33–RO-37 and ED-07/ED-10. Reproduce with the real scheduler and roster service, keeping SQLite readable while injecting repeated completion-write failures. Make affected reads respect the first observed failure and authoritative invalidation while preserving generation fencing and retrying durable completion. Avoid extending grace; verify scoped behavior for healthy unrelated channels.

## Data delta

Preserve the durable first-failure timestamp and generation/write reconciliation semantics. Document and test any additional state or schema change required.

## API contract

Preserve the accepted OpenAPI and events contracts. Update relevant artifacts if the implementation requires a contract change.

## Acceptance criteria

### AC-06

> **Given** the current match's desktop team icons or mobile team selectors are available, with a team list open or closed
>
> **When** FACEIT confirms a terminal outcome for that match, including through an authenticated, valid terminal notification identifying that match
>
> **Then** the extension clears the match, hides both desktop team icons, removes the mobile team selectors, and closes any open team panel or mobile player list for existing and newly joining viewers. A valid authenticated terminal notification for that match is sufficient for clearing it even if a subsequent details retrieval fails. Viewers no longer see nicknames from the ended match.

— `spec.md §5, AC-06, verbatim` · [source](../spec.md)

### AC-11

> **Given** a discovered match has missing nicknames, duplicate player identities, incorrect team sizes, or does not contain the linked FACEIT Player ID
>
> **When** the match details are evaluated for display in the channel
>
> **Then** no desktop team icons or panels and no mobile team selectors or player lists for that match are available in that channel until the two teams and membership are confirmed. A newer trustworthy successful response that contradicts the previously confirmed roster by reporting invalid team sizes, duplicate or missing player identities, missing or empty nicknames, or absence of the linked player invalidates that roster for the affected channel immediately. This authoritative contradiction is distinct from an unsuccessful or untrusted retrieval in AC-12b. Hide its desktop and mobile roster controls and lists until eligible details are confirmed again. Viewers see no fabricated or partial player list.

— `spec.md §5, AC-11, verbatim` · [source](../spec.md)

### AC-12b

> **Given** a current roster has already been confirmed and its channel association is still valid
>
> **When** a verification attempt cannot confirm the existing match because FACEIT is temporarily unavailable
>
> **Then** the last confirmed roster remains available for at most 60 seconds from the first unsuccessful attempt in the current interruption, with temporary unavailability indicated in the extension status. Repeated unsuccessful attempts do not extend this interval. If FACEIT confirms the current eligible roster again within the interval, regular display resumes. Otherwise all desktop team icons and open panels and mobile team selectors and open lists disappear at the deadline and become available again only after eligible current match data has been confirmed. A confirmed terminal notification, link change, superseding match or contradictory newer roster invalidates the previous roster without waiting for the deadline.

— `spec.md §5, AC-12b, verbatim` · [source](../spec.md)

## Checklist

- [x] Reproduce the finding through the normal repository or API entry point with a failing regression test.
- [x] Implement the correction and make the focused regression tests pass.
- [x] Run applicable full backend and frontend regression gates and record evidence.

## Edge cases

- Completion rolled back or ambiguous; repeated failures beyond grace; provider terminal, contradiction, or ordinary preparation before a pending write resolves.
- Late results or terminal webhook while pending, fresh eligible recovery, process restart, and independent unaffected channels.
- Exercise authorized API snapshots and verify both viewer surfaces clear at the proper transition.

## Definition of Done

- [x] Readable storage with temporarily failing verification completion writes never exposes a roster beyond the first observed 60-second grace or after authoritative invalidation. Retrying completion preserves original time, unrelated channels remain correct, and recovery/restart behavior is safe.
- [x] Focused and applicable full regression gates are green.

## Evidence

- RED: five authorized API cases exposed an available or stale roster after completion writes failed (unsuccessful, terminal, preparation, contradiction and membership removal).
- GREEN: the focused API/repository tests and both-surface loopback EBS acceptance passed. Generation fencing, original grace time, deferred supersession, restart with an abandoned claim, repeated failure and recovery are covered.
- GATE: 196 backend tests passed, 7 opt-in skipped; 73 frontend tests passed, 3 opt-in skipped. Ruff, ESLint, backend wheel and frontend TypeScript/Vite build passed. Docker daemon unavailable (integration tier NON-red); direct SQLite/EBS integration passed.
