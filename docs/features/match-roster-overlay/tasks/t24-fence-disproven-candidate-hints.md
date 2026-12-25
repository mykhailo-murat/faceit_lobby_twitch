---
id: "T24"
title: "Fence disproven candidate hints against late notifications"
layer: "infra"
deps: ["T29"]
blocks: ["T28"]
acs: ["AC-11", "AC-12", "AC-13"]
files_hint: ["backend/app/matches/intake_repository.py", "backend/app/matches/verification_repository.py", "backend/app/matches/read_repository.py", "backend/app/matches/models.py", "backend/tests/test_match_intake_repository.py", "backend/tests/test_match_verification_repository.py", "backend/tests/test_match_roster_read.py", "backend/migrations/versions/0006_add_candidate_membership_provenance.py", "backend/tests/test_migrations.py", "docs/features/match-roster-overlay/data-model.md", "docs/features/match-roster-overlay/migrations/04_add_candidate_membership_provenance.up.sql", "docs/features/match-roster-overlay/migrations/04_add_candidate_membership_provenance.down.sql"]
owner: "Backend Lead"
estimate: "5h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T24 — Fence disproven candidate hints against late notifications

## Place in the sequence

- Blocked by: T29.
- Blocks: T28.

## Why (user story)

Approved finding [R4](../_review/review-2026-12-22.md) from the independent review.

Before first eligibility, a late authenticated event re-adds participant hints removed by complete trusted pregame or noneligible details. An unrelated linked channel can then receive preparing or unavailable state from that disproven candidate.

## Inlined context

`backend/app/matches/intake_repository.py:122-127`; `backend/app/matches/verification_repository.py:119-127`; `backend/app/matches/read_repository.py:51-78`; `data-model.md:192,280`; `backend/tests/test_match_verification_repository.py:164-172`.

Keep authoritative-complete candidate membership precedence across late notification intake, using a durable distinction or conservative suppression as needed. Test complete reconciliation followed by distinct old receipt and restart; preserve valid candidate discovery.

Use the existing module boundaries, accepted ADRs, and shared components/tokens. Re-read the cited source artifact where more detail or a contract change is needed.

## Data delta

Determine whether durable membership provenance is needed. If schema changes, update data model and migration artifacts and exercise both migration directions.

## API contract

Preserve the accepted OpenAPI and events contracts; implement the cited behavior through the normal entry points.

## Acceptance criteria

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

### AC-13

> **Given** a FACEIT profile is linked to multiple Twitch channels or separate profiles are linked to different channels
>
> **When** an eligible match is discovered or ends for a linked FACEIT Player ID
>
> **Then** every channel currently linked to a participant in that match receives its corresponding current match state, while channels linked to non-participants are unaffected. Every channel uses the same FACEIT team order for a given match and highlights its own linked player.

— `spec.md §5, AC-13, verbatim` · [source](../spec.md)

## Checklist

- [ ] Keep authoritative-complete candidate membership precedence across late notification intake, using a durable distinction or conservative suppression as needed. Test complete reconciliation followed by distinct old receipt and restart; preserve valid candidate discovery.
- [ ] Reproduce the issue through its normal entry point, then make the regression test pass.
- [ ] Run the relevant repository tests, lint and build gates.

## Edge cases

Before first eligibility, a late authenticated event re-adds participant hints removed by complete trusted pregame or noneligible details. An unrelated linked channel can then receive preparing or unavailable state from that disproven candidate.

## Definition of Done

- [ ] Once complete trusted details disprove a participant hint, a late receipt cannot cause unrelated channel candidate status. Genuine later trusted evidence can update membership and normal discovery still works.
- [ ] Focused and applicable full regression gates are green.
