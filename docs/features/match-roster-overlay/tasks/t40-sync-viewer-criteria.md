---
id: "T40"
title: "Align viewer task metadata with screen states and acceptance tests"
layer: "ui"
deps: ["T17", "T18", "T28"]
blocks: []
acs: ["AC-01", "AC-01b", "AC-02", "AC-07"]
files_hint: ["docs\\features\\match-roster-overlay\\tasks.json", "docs\\features\\match-roster-overlay\\tasks\\t17-render-desktop-team-overlay.md", "docs\\features\\match-roster-overlay\\tasks\\t18-render-mobile-roster-view.md", "docs\\features\\match-roster-overlay\\tasks\\_epic.md", "docs\\features\\match-roster-overlay\\tasks\\tracker.md", "docs\\features\\match-roster-overlay\\verification.md"]
owner: "Frontend Lead"
estimate: "2h"
context_budget: "S"
status: "done"
step: "COMMIT"
---

# T40 — Align viewer task metadata with screen states and acceptance tests

## Place in the sequence

- **Blocked by:** T17, T18, T28.
- **Blocks:** independent re-review and release gate.

## Why (user story)

> Discover my current match
>
> **As a** Broadcaster
>
> **I want** the extension to follow the FACEIT profile linked to my Twitch channel automatically when I play a new match
>
> **So that** my viewers get the correct roster without manual match entry.

> Clear a finished roster
>
> **As a** Viewer
>
> **I want** the roster overlay to reflect match completion or cancellation
>
> **So that** I do not mistake players from a previous match for live participants.

## Inlined context

[Review R20](../_review/review-2026-12-25.md)

Use [screens](../screens.md), [UX flows](../ux-flows.md), [T20](t20-verify-viewer-integration-and-hosted-checks.md) and [T28](t28-complete-local-viewer-acceptance.md) to trace SCR-01, SCR-04 and SCR-06 to the desktop and mobile tests in Viewer.acceptance.test.tsx. Match each criterion to the surface that implements it, including late delivery and clearing the old roster.

## Verification

- [x] Add applicable IDs to T17 and T18 in tasks.json and their frontmatter. Align the criteria excerpts and screen references with the specification.
- [x] Verify all four IDs reach a UI task and a component or integration test. Check the existing mappings and completed task statuses.
- [x] Validate the JSON, compare the task metadata and run the relevant viewer tests. Record evidence in verification.md.

## Acceptance criteria

### AC-01

> **Given** a Broadcaster's Twitch channel links a pre-enrolled test player and the linked player starts a regular FACEIT CS2 match whose lifecycle notifications are delivered
>
> **When** the match is confirmed to be in gameplay with a complete match roster containing the linked FACEIT Player ID
>
> **Then** the channel's current match becomes available automatically through two desktop team icons and two team selectors in the opened mobile extension, without any match entry or additional broadcaster action.

### AC-01b

> **Given** a match lifecycle notification has identified a candidate match, but FACEIT still reports preparations, its verification is temporarily unavailable, or its details are incomplete
>
> **When** a subsequent verification can be attempted within the defined retry budget
>
> **Then** the extension automatically rechecks the known match until FACEIT confirms gameplay and complete eligible details, a terminal outcome is confirmed, or the defined observation window or failure retry budget is exhausted. A successful confirmation that the match is still preparing is an ordinary pre-game state, with no temporary-unavailability status. Once the match becomes eligible, the corresponding desktop team icons or mobile team selectors are available. If required information remains unavailable or incomplete after the failure retry budget is exhausted, the unconfirmed roster remains hidden and temporary unavailability is reported; a later relevant notification may trigger another verification attempt. This does not require discovery of a match whose notifications were never received.

### AC-02

> **Given** the extension has identified a linked player's match and FACEIT reports that the match is still preparing for gameplay
>
> **When** its match roster becomes available before game start
>
> **Then** desktop team icons and panels remain hidden and the mobile extension offers no team selections or player lists until FACEIT confirms gameplay and the complete eligible roster. Creation or readiness alone does not establish gameplay. The discovered match is rechecked as described in AC-01b during its pre-game observation window. If a subsequent trustworthy current evaluation of a previously confirmed match affirmatively reports ordinary preparation instead of ongoing gameplay, that roster loses eligibility immediately and both surfaces close its lists. Restore only after a fresh eligible ongoing confirmation for the still-latest, nonterminal match. An unsuccessful or inconclusive retrieval follows the temporary-failure behavior in AC-12b.

### AC-07

> **Given** a linked profile has a confirmed terminal outcome for a previous match or a distinct confirmed current match
>
> **When** a duplicate or late match lifecycle notification for the previous match arrives
>
> **Then** the extension keeps the previous match cleared and preserves any distinct confirmed current match. An ended or superseded match cannot become current again because of an older notification.

## Definition of Done

- [x] UI task metadata traces each applicable criterion to its screen state and a viewer test. Task files and the index agree.
- [x] Complete the verification steps and submit for independent review.
