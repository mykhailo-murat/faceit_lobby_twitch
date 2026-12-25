---
id: "T39"
title: "Preserve equal-start candidates during upgrade from 0006"
layer: "migration"
deps: ["T38"]
blocks: []
acs: ["AC-07b"]
files_hint: ["backend/migrations/versions/0007_create_superseded_player_matches.py", "backend/migrations/versions/0008_backfill_late_older_match_fences.py", "backend/tests/test_migrations.py", "backend/tests/test_match_acceptance.py", "docs\\features\\match-roster-overlay\\migrations\\05_create_superseded_player_matches.up.sql", "docs\\features\\match-roster-overlay\\data-model.md", "docs\\features\\match-roster-overlay\\adr\\0004-store-canonical-match-and-player-selection-state.md", "docs\\features\\match-roster-overlay\\verification.md"]
owner: "Backend Lead"
estimate: "6h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T39 — Preserve equal-start candidates during upgrade from 0006

## Place in the sequence

- **Blocked by:** T38.
- **Blocks:** independent re-review and release gate.

## Why (user story)

> Clear a finished roster
>
> **As a** Viewer
>
> **I want** the roster overlay to reflect match completion or cancellation
>
> **So that** I do not mistake players from a previous match for live participants.

## Inlined context

[Review R19](../_review/review-2026-12-25.md)

Reconcile [the backfill rule](../data-model.md) with [T37](t37-recheck-indeterminate-equal-start.md). For upgrades starting at 0006, compare canonical gameplay starts against each player's confirmed high-water. Backfill permanent exclusions only for reliably older memberships. Preserve existing fences on databases already upgraded. Align the staged SQL, live migration and documented upgrade policy.

## Verification

- [x] Reproduce R19 by seeding two complete rosters with identical starts and a selected incumbent at 0006. Upgrade to head and verify the candidate has no permanent fence.
- [x] Verify that a later relevant notification and a trusted newer provider result advance selection through the signed roster API. Check the incumbent remains selected until then.
- [x] Cover strictly older and unknown starts, independent players, pre-existing fences and restart. Exercise downgrade and reapply on a disposable database.
- [x] Run migration and acceptance tests, the backend gate and diff check. Record evidence in verification.md.

## Acceptance criteria

### AC-07b

> **Given** a linked profile has one confirmed current match and FACEIT subsequently confirms a distinct eligible match involving that profile with a later gameplay start time
>
> **When** the newer confirmed match becomes eligible while the older match has no confirmed terminal outcome
>
> **Then** the extension replaces the older match with the newer one and clears any open desktop panel or mobile player list for the older match. Both new desktop team icons and mobile team selectors are available with their lists closed. Later notifications or verification results for the older match do not restore it or clear the newer match. When the source does not establish that a candidate is newer, the previously confirmed current match remains selected while it is eligible. A distinct candidate with an equal, earlier or indeterminate gameplay start cannot replace the player's latest confirmed match even after that prior match loses eligibility or terminates. Retain the player's latest confirmed start for subsequent comparisons. A fresh eligible confirmation of the same latest match can restore its roster while the match is nonterminal and remains the latest confirmed selection.

## Definition of Done

- [x] Equal starts remain eligible for rechecking after upgrade from 0006. A verified later start advances selection and existing permanent fences survive.
- [x] Complete the verification steps and submit for independent review.
