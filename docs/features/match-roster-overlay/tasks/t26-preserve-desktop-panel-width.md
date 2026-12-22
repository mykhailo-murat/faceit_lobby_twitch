---
id: "T26"
title: "Preserve roster panel width on constrained desktop video"
layer: "ui"
deps: ["T25"]
blocks: ["T28"]
acs: ["AC-03b"]
files_hint: ["extension/src/viewer/DesktopRosterOverlay.module.css", "extension/src/viewer/TeamRosterList.module.css", "extension/src/viewer/DesktopRosterOverlay.test.tsx", "docs/features/match-roster-overlay/verification.md", "extension/tests/desktop-geometry.mjs"]
owner: "Frontend Lead"
estimate: "2h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T26 — Preserve roster panel width on constrained desktop video

## Place in the sequence

- Blocked by: T25.
- Blocks: T28.

## Why (user story)

Approved finding [R6](../_review/review-2026-12-22.md) from the independent review.

The 10rem minimum makes the panel about 33% at 480 CSS pixels and 50% at 320, rather than approximately one fifth. The screen contract calls for wrapping without enlarging the panel.

## Inlined context

`extension/src/viewer/DesktopRosterOverlay.module.css:63-66`; `spec.md:135`; `screens.md:38` (SCR-02/03).

Constrain outer panel width near 20% at representative small and large viewport sizes. Maintain readable wrapping and scrolling and preserve the opposite team control.

Use the existing module boundaries, accepted ADRs, and shared components/tokens. Re-read the cited source artifact where more detail or a contract change is needed.

## Data delta

No planned DB changes.

## API contract

Preserve the accepted OpenAPI and events contracts; implement the cited behavior through the normal entry points.

## Acceptance criteria

### AC-03b

> **Given** both team icons are available on the desktop overlay for the current match
>
> **When** the Viewer hovers over either team icon
>
> **Then** its team panel opens from the matching edge and occupies approximately one fifth of the video width. The panel identifies that team and displays its five FACEIT nicknames. The left team follows the first team in the FACEIT source order and the right team follows the second team, with the linked player's nickname highlighted wherever it occurs. These assignments remain consistent when gameplay sides change.

— `spec.md §5, AC-03b, verbatim` · [source](../spec.md)

## Checklist

- [ ] Constrain outer panel width near 20% at representative small and large viewport sizes. Maintain readable wrapping and scrolling and preserve the opposite team control.
- [ ] Reproduce the issue through its normal entry point, then make the regression test pass.
- [ ] Run the relevant repository tests, lint and build gates.

## Edge cases

The 10rem minimum makes the panel about 33% at 480 CSS pixels and 50% at 320, rather than approximately one fifth. The screen contract calls for wrapping without enlarging the panel.

## Definition of Done

- [ ] Browser geometry checks establish approximately one-fifth video width including panel padding at representative narrow and wide overlay dimensions, with names wrapped/scrollable and the opposite trigger visible.
- [ ] Focused and applicable full regression gates are green.
