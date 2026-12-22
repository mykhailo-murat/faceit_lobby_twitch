---
id: "T27"
title: "Reconcile distinct provider grace interruptions across viewer closure"
layer: "ui"
deps: ["T29"]
blocks: ["T28"]
acs: ["AC-04", "AC-12b"]
files_hint: ["extension/src/viewer/useRosterController.ts", "extension/src/viewer/useRosterController.test.tsx", "extension/src/viewer/api.ts", "backend/app/matches/read_repository.py", "backend/app/matches/schemas.py", "docs/features/match-roster-overlay/contracts/openapi.yaml", "extension/src/viewer/api.test.ts", "extension/src/viewer/DesktopRosterOverlay.test.tsx", "extension/src/viewer/MobileRosterView.test.tsx", "backend/tests/test_match_roster_read.py", "backend/tests/test_match_roster_api.py", "docs/features/match-roster-overlay/contracts/api-sync-report.md", "docs/features/match-roster-overlay/adr/0002-poll-channel-roster-state-every-three-seconds.md"]
owner: "Frontend Lead"
estimate: "5h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T27 — Reconcile distinct provider grace interruptions across viewer closure

## Place in the sequence

- Blocked by: T29.
- Blocks: T28.

## Why (user story)

Approved finding [R7](../_review/review-2026-12-22.md) from the independent review.

For the same channel and match identity, a prior local grace deadline remains cached through host closure or read errors. If recovery occurs while unseen and a separate outage occurs before reopening, a new legitimate server grace interval is incorrectly clamped to the old expired deadline.

## Inlined context

`extension/src/viewer/useRosterController.ts:51-55,154-162`; `extension/src/viewer/useRosterController.test.tsx:82-99`; `spec.md:239`; `screens.md:37`; ADR 0002.

Reconcile authoritative current interruption state, including unseen recovery, while retaining the conservative original deadline for a continuous interruption. If a contract change is needed, update schema/API/tests consistently. Cover reopening after an unseen recovery, local expiry, and repeated failed reads.

Use the existing module boundaries, accepted ADRs, and shared components/tokens. Re-read the cited source artifact where more detail or a contract change is needed.

## Data delta

No planned DB changes.

## API contract

Preserve the current closed snapshot contract unless an explicit interruption marker is necessary; synchronize API, decoder and tests if changed.

## Acceptance criteria

### AC-04

> **Given** a current match and its complete match roster are already known to the extension
>
> **When** a Viewer joins the stream or reloads the extension during gameplay
>
> **Then** both desktop team icons are available with their panels initially closed, or both mobile team selectors are available with neither player list expanded when the mobile extension opens. The Viewer can reveal the corresponding current team without waiting for another match lifecycle notification or a new match.

— `spec.md §5, AC-04, verbatim` · [source](../spec.md)

### AC-12b

> **Given** a current roster has already been confirmed and its channel association is still valid
>
> **When** a verification attempt cannot confirm the existing match because FACEIT is temporarily unavailable
>
> **Then** the last confirmed roster remains available for at most 60 seconds from the first unsuccessful attempt in the current interruption, with temporary unavailability indicated in the extension status. Repeated unsuccessful attempts do not extend this interval. If FACEIT confirms the current eligible roster again within the interval, regular display resumes. Otherwise all desktop team icons and open panels and mobile team selectors and open lists disappear at the deadline and become available again only after eligible current match data has been confirmed. A confirmed terminal notification, link change, superseding match or contradictory newer roster invalidates the previous roster without waiting for the deadline.

— `spec.md §5, AC-12b, verbatim` · [source](../spec.md)

## Checklist

- [ ] Reconcile authoritative current interruption state, including unseen recovery, while retaining the conservative original deadline for a continuous interruption. If a contract change is needed, update schema/API/tests consistently. Cover reopening after an unseen recovery, local expiry, and repeated failed reads.
- [ ] Reproduce the issue through its normal entry point, then make the regression test pass.
- [ ] Run the relevant repository tests, lint and build gates.

## Edge cases

For the same channel and match identity, a prior local grace deadline remains cached through host closure or read errors. If recovery occurs while unseen and a separate outage occurs before reopening, a new legitimate server grace interval is incorrectly clamped to the old expired deadline.

## Definition of Done

- [ ] A viewer reopening during a distinct second outage receives the new valid grace roster with selections closed. A continuous outage never extends its original deadline, including local failures and late responses.
- [ ] Focused and applicable full regression gates are green.
