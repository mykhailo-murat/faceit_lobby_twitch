---
id: "T38"
title: "Preserve observed precedence when journal persistence fails before terminal intake"
layer: "infra"
deps: ["T37"]
blocks: ["T39", "T41"]
acs: ["AC-07", "AC-07b", "AC-12b"]
files_hint: ["backend/app/matches/scheduler.py", "backend/app/matches/routes.py", "backend/app/matches/intake_repository.py", "backend/app/matches/verification_repository.py", "backend/app/matches/work_repository.py", "backend/app/matches/read_repository.py", "backend/app/matches/precedence.py", "backend/tests/test_match_acceptance.py", "backend/tests/test_match_intake_repository.py", "backend/tests/test_match_scheduler.py", "backend/tests/test_match_verification_repository.py", "docs/features/match-roster-overlay/data-model.md", "docs/features/match-roster-overlay/sad.md", "docs/features/match-roster-overlay/adr/0005-schedule-bounded-match-verification-in-ebs.md", "docs/features/match-roster-overlay/verification.md"]
owner: "Backend Lead"
estimate: "6h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T38 — Preserve observed precedence when journal persistence fails before terminal intake

## Place in the sequence

- **Blocked by:** T37 — Keep equal-start full-overlap candidates eligible for later verification.
- **Blocks:** independent re-review and release gate.
- **Lane:** verification and intake recovery. Follow the generation and precedence guarantees established in T31–T37.

## Why (user story)

> **As a** Viewer
>
> **I want** the roster overlay to reflect match completion or cancellation
>
> **So that** I do not mistake players from a previous match for live participants.
>
> — `spec.md §4, US-05` · [source](../spec.md)

> **As a** Viewer
>
> **I want** the overlay to present confirmed match data associated with the Twitch channel I am watching
>
> **So that** other channels, incomplete rosters and untrusted notifications cannot mislead me.
>
> — `spec.md §4, US-07` · [source](../spec.md)

Approved [R18](../_review/review-2026-12-23-r4.md) reproduces the missing pre-journal terminal race through the signed roster API. A newer eligible provider observation is held in scheduler memory and its journal write fails. Terminal intake increments the generation and stops work without retaining the observed precedence. This allows a displaced older roster to reappear, including after restart. T34 covered a durable journal but left the pre-journal case open.

## Inlined context

> Store match-wide terminal and valid-roster state, per-player selected match and last confirmed start high-water, and work/receipts with UTC due/failure timestamps. Apply independent player decisions in one short transaction per verification. A newer candidate only supersedes for a player with a strictly newer confirmed start; indeterminate ordering preserves the existing eligible selection. Terminal or structural invalidation never resets player high-water.
>
> — `sad.md §4, canonical state and precedence` · [source](../sad.md)

The single-process scheduler retains one pending provider result and attempts a generation-checked journal write before committing publication. A terminal webhook must apply its durable disposition even when subsequent provider access fails. Read [T34](t34-preserve-precedence-terminal-journal.md), [T36](t36-guard-recovery-evidence.md), [data model](../data-model.md), [ADR 0005](../adr/0005-schedule-bounded-match-verification-in-ebs.md) and [test plan](../test-plan.md) for existing recovery semantics and constraints.

## Data delta

Reuse existing durable receipts, generation checks, `pending_observation`, `recovery_pending`, player selections and displacement fences. Keep terminal disposition and authoritative precedence updates atomic, including when the scheduler's journal write previously failed. Where a storage failure prevents establishable precedence, preserve recoverable uncertainty without exposing an affected displaced roster. If schema changes are needed, include aligned staged/live migrations and upgrade/downgrade/reapply tests.

## API contract

- `POST /api/v1/matches/faceit/webhook` returns `204` after durable acceptance of terminal disposition; preserve deduplication, authorization and safe failure reporting.
- `GET /api/v1/channels/{channel_id}/match-roster` continues to return the authorized channel's effective state without initiating a provider call.

— [OpenAPI](../contracts/openapi.yaml), `receiveFaceitNotification` / `getChannelRoster`.

## Acceptance criteria

### AC-07

> **Given** a linked profile has a confirmed terminal outcome for a previous match or a distinct confirmed current match
>
> **When** a duplicate or late match lifecycle notification for the previous match arrives
>
> **Then** the extension keeps the previous match cleared and preserves any distinct confirmed current match. An ended or superseded match cannot become current again because of an older notification.
>
> — `spec.md §5, AC-07` · [source](../spec.md)

### AC-07b

> **Given** a linked profile has one confirmed current match and FACEIT subsequently confirms a distinct eligible match involving that profile with a later gameplay start time
>
> **When** the newer confirmed match becomes eligible while the older match has no confirmed terminal outcome
>
> **Then** the extension replaces the older match with the newer one and clears any open desktop panel or mobile player list for the older match. Both new desktop team icons and mobile team selectors are available with their lists closed. Later notifications or verification results for the older match do not restore it or clear the newer match. When the source does not establish that a candidate is newer, the previously confirmed current match remains selected while it is eligible. A distinct candidate with an equal, earlier or indeterminate gameplay start cannot replace the player's latest confirmed match even after that prior match loses eligibility or terminates. Retain the player's latest confirmed start for subsequent comparisons. A fresh eligible confirmation of the same latest match can restore its roster while the match is nonterminal and remains the latest confirmed selection.
>
> — `spec.md §5, AC-07b` · [source](../spec.md)

### AC-12b

> **Given** a current roster has already been confirmed and its channel association is still valid
>
> **When** a verification attempt cannot confirm the existing match because FACEIT is temporarily unavailable
>
> **Then** the last confirmed roster remains available for at most 60 seconds from the first unsuccessful attempt in the current interruption, with temporary unavailability indicated in the extension status. Repeated unsuccessful attempts do not extend this interval. If FACEIT confirms the current eligible roster again within the interval, regular display resumes. Otherwise all desktop team icons and open panels and mobile team selectors and open lists disappear at the deadline and become available again only after eligible current match data has been confirmed. A confirmed terminal notification, link change, superseding match or contradictory newer roster invalidates the previous roster without waiting for the deadline.
>
> — `spec.md §5, AC-12b` · [source](../spec.md)

## Checklist

- [x] Pin R18 with a signed API test using `m` at start 42 and `new` at start 43 sharing player A only. Fail the journal write after `new` is observed, verify A's old roster is hidden and B retains `m`, accept `FINISHED(new)`, then check both channels before and after restart and an upward revision of `m`'s start.
- [x] Reconcile authoritative, current-generation observed precedence with terminal intake when journal persistence has failed, and retain valid recovery state if facts cannot be durably established. Preserve generation fences and atomic terminal acknowledgement.
- [x] Verify duplicate callback, stale pending result, terminal-before-observation, journaled observation, failed/ambiguous terminal transaction, restart and independent-channel behavior. Ensure obsolete outcomes cannot reopen terminal visibility or override genuinely newer selection.
- [x] Update the affected data model, SAD or ADR if persisted semantics change, and record RED, GREEN and gate evidence in `verification.md`.

## Edge cases

| Case | Behaviour |
|---|---|
| Eligible result observed, journal write fails, then terminal accepted | Terminal roster stays hidden; displaced player's old roster cannot reappear; independent players retain their state. |
| Duplicate terminal callback or rejected stale generation | Precedence and terminal disposition remain idempotent. |
| Terminal accepted before eligible evidence exists | Terminal fencing prevents a stale provider result from publishing a roster; recovery follows the existing uncertainty policy. |
| Abandoned or uncertain claim | Keep recoverable uncertainty where authoritative membership cannot be established and preserve known per-player fences. |
| Restart after accepted terminal | Durable precedence and terminal disposition remain correct, including after a revised older start. |

## Definition of Done

- [x] Signed EBS API regression proves an authoritative newer observation survives terminal intake after a failed journal write, preserving displaced-player high-water, unrelated channels and terminal fencing across duplicate callbacks and restart.
- [x] Focused TDD regression, full backend gate, Ruff and `git diff --check` pass. Run affected frontend integration tests if API-visible behavior changes.
- [x] Prior T34–T37 guarantees remain covered and evidence is recorded before committing.

## Evidence

See [T38 verification](../verification.md#review-follow-up-t38--terminal-intake-after-a-failed-journal-write) for the failing assertion, corrected behavior and gate results.
