---
id: "T23"
title: "Honor upstream Retry-After on failed match verification"
layer: "domain"
deps: ["T29"]
blocks: ["T28", "T41"]
acs: ["AC-01b", "AC-12b"]
files_hint: ["backend/app/integrations/faceit/client.py", "backend/app/matches/scheduler.py", "backend/tests/test_match_details.py", "backend/tests/test_match_scheduler.py", "backend/tests/test_match_verification_policy.py"]
owner: "Backend Lead"
estimate: "3h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T23 — Honor upstream Retry-After on failed match verification

## Place in the sequence

- Blocked by: T29.
- Blocks: T28.

## Why (user story)

Approved finding [R3](../_review/review-2026-12-22.md) from the independent review.

Only HTTP 429 carries Retry-After into the typed outcome. An unsuccessful HTTP 503 with a valid Retry-After can trigger a new verification after the shorter five-second local interval.

## Inlined context

`backend/app/integrations/faceit/client.py:139-145`; `backend/app/matches/scheduler.py:104`; `adr/0005-schedule-bounded-match-verification-in-ebs.md:34`; `contracts/events.md:114`.

Propagate a valid normalized upstream Retry-After on applicable unsuccessful match statuses and preserve existing configuration call behavior. Test the 503 cooldown through provider and scheduler boundaries.

Use the existing module boundaries, accepted ADRs, and shared components/tokens. Re-read the cited source artifact where more detail or a contract change is needed.

## Data delta

No planned DB changes.

## API contract

Preserve the accepted OpenAPI and events contracts; implement the cited behavior through the normal entry points.

## Acceptance criteria

### AC-01b

> **Given** a match lifecycle notification has identified a candidate match, but FACEIT still reports preparations, its verification is temporarily unavailable, or its details are incomplete
>
> **When** a subsequent verification can be attempted within the defined retry budget
>
> **Then** the extension automatically rechecks the known match until FACEIT confirms gameplay and complete eligible details, a terminal outcome is confirmed, or the defined observation window or failure retry budget is exhausted. A successful confirmation that the match is still preparing is an ordinary pre-game state, with no temporary-unavailability status. Once the match becomes eligible, the corresponding desktop team icons or mobile team selectors are available. If required information remains unavailable or incomplete after the failure retry budget is exhausted, the unconfirmed roster remains hidden and temporary unavailability is reported; a later relevant notification may trigger another verification attempt. This does not require discovery of a match whose notifications were never received.

— `spec.md §5, AC-01b, verbatim` · [source](../spec.md)

### AC-12b

> **Given** a current roster has already been confirmed and its channel association is still valid
>
> **When** a verification attempt cannot confirm the existing match because FACEIT is temporarily unavailable
>
> **Then** the last confirmed roster remains available for at most 60 seconds from the first unsuccessful attempt in the current interruption, with temporary unavailability indicated in the extension status. Repeated unsuccessful attempts do not extend this interval. If FACEIT confirms the current eligible roster again within the interval, regular display resumes. Otherwise all desktop team icons and open panels and mobile team selectors and open lists disappear at the deadline and become available again only after eligible current match data has been confirmed. A confirmed terminal notification, link change, superseding match or contradictory newer roster invalidates the previous roster without waiting for the deadline.

— `spec.md §5, AC-12b, verbatim` · [source](../spec.md)

## Checklist

- [ ] Propagate a valid normalized upstream Retry-After on applicable unsuccessful match statuses and preserve existing configuration call behavior. Test the 503 cooldown through provider and scheduler boundaries.
- [ ] Reproduce the issue through its normal entry point, then make the regression test pass.
- [ ] Run the relevant repository tests, lint and build gates.

## Edge cases

Only HTTP 429 carries Retry-After into the typed outcome. An unsuccessful HTTP 503 with a valid Retry-After can trigger a new verification after the shorter five-second local interval.

## Definition of Done

- [ ] A 503 verification response with a valid Retry-After suppresses all new known-match provider starts until the minimum cooldown while retaining durable due work; malformed and absent values follow the bounded fallback policy.
- [ ] Focused and applicable full regression gates are green.
