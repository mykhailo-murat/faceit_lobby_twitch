---
id: "T21"
title: "Report temporary unavailability for exhausted incomplete candidates"
layer: "app"
deps: ["T29"]
blocks: ["T28"]
acs: ["AC-01b", "AC-11", "AC-12"]
files_hint: ["backend/app/integrations/faceit/match_details.py", "backend/app/matches/verification_policy.py", "backend/app/matches/verification_repository.py", "backend/app/matches/read_repository.py", "backend/tests/test_match_verification_policy.py", "backend/tests/test_match_roster_read.py", "extension/src/viewer/Viewer.acceptance.test.tsx"]
owner: "Backend Lead"
estimate: "4h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T21 — Report temporary unavailability for exhausted incomplete candidates

## Place in the sequence

- Blocked by: T29.
- Blocks: T28.

## Why (user story)

Approved finding [R1](../_review/review-2026-12-22.md) from the independent review.

A never-eligible candidate with persistently incomplete trusted details exhausts as `invalid_roster`. Its roster is correctly hidden, but desktop highlight omits temporary failure and mobile shows ordinary absence. This violates AC-01b after the failure budget.

## Inlined context

`backend/app/integrations/faceit/match_details.py:75-90`; `backend/app/matches/verification_policy.py:35-49`; `backend/app/matches/read_repository.py:74-77`; `extension/src/viewer/RosterStatus.tsx:13-18`; `spec.md:111`; `test-plan.md:36` (RO-04).

Distinguish initial incomplete candidate exhaustion from authoritative contradiction of a previously confirmed roster. Preserve immediate invalidation for AC-11. Exercise all bounded attempts, both surface status presentations and reopening on genuinely later evidence.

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

### AC-11

> **Given** a discovered match has missing nicknames, duplicate player identities, incorrect team sizes, or does not contain the linked FACEIT Player ID
>
> **When** the match details are evaluated for display in the channel
>
> **Then** no desktop team icons or panels and no mobile team selectors or player lists for that match are available in that channel until the two teams and membership are confirmed. A newer trustworthy successful response that contradicts the previously confirmed roster by reporting invalid team sizes, duplicate or missing player identities, missing or empty nicknames, or absence of the linked player invalidates that roster for the affected channel immediately. This authoritative contradiction is distinct from an unsuccessful or untrusted retrieval in AC-12b. Hide its desktop and mobile roster controls and lists until eligible details are confirmed again. Viewers see no fabricated or partial player list.

— `spec.md §5, AC-11, verbatim` · [source](../spec.md)

### AC-12

> **Given** the channel is unconfigured, a match has not been confirmed, or required match information cannot currently be obtained
>
> **When** a Viewer accesses the roster overlay
>
> **Then** the desktop team icons and panels are hidden if there is no eligible confirmed roster, leaving the video unobstructed. The desktop compact failure status is revealed when the Viewer highlights the extension in the Twitch player menu and disappears when the native highlight ends. In the opened mobile extension, team selectors and player lists are unavailable if there is no eligible roster, and the normal no-match state is distinguishable from temporary retrieval failure. Closing the mobile extension leaves the stream unobstructed. A confirmed terminal outcome or link change always removes the now-ineligible roster.

— `spec.md §5, AC-12, verbatim` · [source](../spec.md)

## Checklist

- [ ] Distinguish initial incomplete candidate exhaustion from authoritative contradiction of a previously confirmed roster. Preserve immediate invalidation for AC-11. Exercise all bounded attempts, both surface status presentations and reopening on genuinely later evidence.
- [ ] Reproduce the issue through its normal entry point, then make the regression test pass.
- [ ] Run the relevant repository tests, lint and build gates.

## Edge cases

A never-eligible candidate with persistently incomplete trusted details exhausts as `invalid_roster`. Its roster is correctly hidden, but desktop highlight omits temporary failure and mobile shows ordinary absence. This violates AC-01b after the failure budget.

## Definition of Done

- [ ] A real candidate with incomplete roster exhausts its bounded retries, persists temporary unavailability, shows the proper hidden/no-roster status on desktop highlight and mobile, and recovers after genuinely later evidence. Previously active contradictory details still invalidate immediately.
- [ ] Focused and applicable full regression gates are green.
