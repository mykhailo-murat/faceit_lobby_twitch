---
id: "T28"
title: "Complete planned local viewer integration and timing evidence"
layer: "tests"
deps: ["T21", "T22", "T23", "T24", "T26", "T27"]
blocks: ["T40"]
acs: ["AC-02", "AC-04", "AC-06", "AC-07", "AC-07b", "AC-08", "AC-09", "AC-11", "AC-12b", "AC-13"]
files_hint: ["backend/tests/match_viewer_fixture.py", "extension/src/viewer/Viewer.acceptance.test.tsx", "backend/tests/test_match_performance.py", "docs/features/match-roster-overlay/verification.md", "backend/tests/channel_ui_fixture.py", "extension/src/viewer/useRosterController.ts", "extension/src/viewer/useRosterController.test.tsx", "docs/features/match-roster-overlay/adr/0002-poll-channel-roster-state-every-three-seconds.md", "docs/features/match-roster-overlay/screens.md"]
owner: "Tech Lead"
estimate: "8h"
context_budget: "L"   # justified: integrated acceptance spans both viewer modes and multiple lifecycle branches
status: "done"
step: "COMMIT"
---

# T28 — Complete planned local viewer integration and timing evidence

## Place in the sequence

- Blocked by: T21, T22, T23, T24, T26, T27.
- Blocks: —.

## Why (user story)

Approved finding [R8](../_review/review-2026-12-22.md) from the independent review.

Through-UI cases remain missing for active→preparation recovery, fresh midmatch/terminal entry, older replay and nonterminal supersession, eligible replacement and ambiguous/canceled config reconciliation, mounted denial/recovery, contradictory roster and earlier grace invalidation/stalled-read recovery, and same-player multi-channel isolation. Focused tests cover portions but do not execute the planned integrated transitions. Larger local timing workloads are still pending.

## Inlined context

`extension/src/viewer/Viewer.acceptance.test.tsx:108-210`; `backend/tests/match_viewer_fixture.py:50-58`; `test-plan.md:33-87,169-176`; `verification.md:43`.

Expand the existing disposable EBS and viewer fixture to drive these transitions. Execute remaining planned local pacing cohorts and report actual measurements; keep explicitly approved hosted evidence open until available.

Use the existing module boundaries, accepted ADRs, and shared components/tokens. Re-read the cited source artifact where more detail or a contract change is needed.

## Data delta

No planned DB changes.

## API contract

Preserve the accepted OpenAPI and events contracts; implement the cited behavior through the normal entry points.

## Acceptance criteria

### AC-02

> **Given** the extension has identified a linked player's match and FACEIT reports that the match is still preparing for gameplay
>
> **When** its match roster becomes available before game start
>
> **Then** desktop team icons and panels remain hidden and the mobile extension offers no team selections or player lists until FACEIT confirms gameplay and the complete eligible roster. Creation or readiness alone does not establish gameplay. The discovered match is rechecked as described in AC-01b during its pre-game observation window. If a subsequent trustworthy current evaluation of a previously confirmed match affirmatively reports ordinary preparation instead of ongoing gameplay, that roster loses eligibility immediately and both surfaces close its lists. Restore only after a fresh eligible ongoing confirmation for the still-latest, nonterminal match. An unsuccessful or inconclusive retrieval follows the temporary-failure behavior in AC-12b.

— `spec.md §5, AC-02, verbatim` · [source](../spec.md)

### AC-04

> **Given** a current match and its complete match roster are already known to the extension
>
> **When** a Viewer joins the stream or reloads the extension during gameplay
>
> **Then** both desktop team icons are available with their panels initially closed, or both mobile team selectors are available with neither player list expanded when the mobile extension opens. The Viewer can reveal the corresponding current team without waiting for another match lifecycle notification or a new match.

— `spec.md §5, AC-04, verbatim` · [source](../spec.md)

### AC-06

> **Given** the current match's desktop team icons or mobile team selectors are available, with a team list open or closed
>
> **When** FACEIT confirms a terminal outcome for that match, including through an authenticated, valid terminal notification identifying that match
>
> **Then** the extension clears the match, hides both desktop team icons, removes the mobile team selectors, and closes any open team panel or mobile player list for existing and newly joining viewers. A valid authenticated terminal notification for that match is sufficient for clearing it even if a subsequent details retrieval fails. Viewers no longer see nicknames from the ended match.

— `spec.md §5, AC-06, verbatim` · [source](../spec.md)

### AC-07

> **Given** a linked profile has a confirmed terminal outcome for a previous match or a distinct confirmed current match
>
> **When** a duplicate or late match lifecycle notification for the previous match arrives
>
> **Then** the extension keeps the previous match cleared and preserves any distinct confirmed current match. An ended or superseded match cannot become current again because of an older notification.

— `spec.md §5, AC-07, verbatim` · [source](../spec.md)

### AC-07b

> **Given** a linked profile has one confirmed current match and FACEIT subsequently confirms a distinct eligible match involving that profile with a later gameplay start time
>
> **When** the newer confirmed match becomes eligible while the older match has no confirmed terminal outcome
>
> **Then** the extension replaces the older match with the newer one and clears any open desktop panel or mobile player list for the older match. Both new desktop team icons and mobile team selectors are available with their lists closed. Later notifications or verification results for the older match do not restore it or clear the newer match. When the source does not establish that a candidate is newer, the previously confirmed current match remains selected while it is eligible. A distinct candidate with an equal, earlier or indeterminate gameplay start cannot replace the player's latest confirmed match even after that prior match loses eligibility or terminates. Retain the player's latest confirmed start for subsequent comparisons. A fresh eligible confirmation of the same latest match can restore its roster while the match is nonterminal and remains the latest confirmed selection.

— `spec.md §5, AC-07b, verbatim` · [source](../spec.md)

### AC-08

> **Given** a Broadcaster's channel link refers to a profile with a current match
>
> **When** the Broadcaster replaces or unlinks the saved profile
>
> **Then** viewers of that channel stop receiving the prior profile's roster and any open desktop or mobile list showing it is cleared, including after subsequent notifications for the old profile. If the new linked profile has a known current match, its desktop team icons and mobile team selectors become available with their lists closed. Other channels linked to either profile retain their own associations.

— `spec.md §5, AC-08, verbatim` · [source](../spec.md)

### AC-09

> **Given** a Viewer is authorized for one Twitch channel
>
> **When** the Viewer attempts to read roster state through a different channel identity or change a channel's match or link state
>
> **Then** the action is denied, the other channel's state is protected, and neither channel's saved state changes. Public FACEIT profile information remains independently accessible from FACEIT.

— `spec.md §5, AC-09, verbatim` · [source](../spec.md)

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

### AC-13

> **Given** a FACEIT profile is linked to multiple Twitch channels or separate profiles are linked to different channels
>
> **When** an eligible match is discovered or ends for a linked FACEIT Player ID
>
> **Then** every channel currently linked to a participant in that match receives its corresponding current match state, while channels linked to non-participants are unaffected. Every channel uses the same FACEIT team order for a given match and highlights its own linked player.

— `spec.md §5, AC-13, verbatim` · [source](../spec.md)

## Checklist

- [ ] Expand the existing disposable EBS and viewer fixture to drive these transitions. Execute remaining planned local pacing cohorts and report actual measurements; keep explicitly approved hosted evidence open until available.
- [ ] Reproduce the issue through its normal entry point, then make the regression test pass.
- [ ] Run the relevant repository tests, lint and build gates.

## Edge cases

Through-UI cases remain missing for active→preparation recovery, fresh midmatch/terminal entry, older replay and nonterminal supersession, eligible replacement and ambiguous/canceled config reconciliation, mounted denial/recovery, contradictory roster and earlier grace invalidation/stalled-read recovery, and same-player multi-channel isolation. Focused tests cover portions but do not execute the planned integrated transitions. Larger local timing workloads are still pending.

## Definition of Done

- [ ] Both actual viewer surfaces exercise each enumerated local integration transition with correct identities, complete roster, closed stale lists, and authorization status. Run and record the remaining planned local NF workloads and gates, with precise hosted-only blockers retained.
- [ ] Focused and applicable full regression gates are green.
