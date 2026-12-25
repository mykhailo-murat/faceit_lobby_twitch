---
id: "T25"
title: "Limit desktop roster hit regions to actual controls"
layer: "ui"
deps: ["T29"]
blocks: ["T26"]
acs: ["AC-03", "AC-05"]
files_hint: ["extension/src/viewer/DesktopRosterOverlay.module.css", "extension/src/viewer/DesktopRosterOverlay.tsx", "extension/src/viewer/DesktopRosterOverlay.test.tsx", "docs/features/match-roster-overlay/verification.md", "extension/tests/desktop-geometry.mjs"]
owner: "Frontend Lead"
estimate: "4h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T25 — Limit desktop roster hit regions to actual controls

## Place in the sequence

- Blocked by: T29.
- Blocks: T26.

## Why (user story)

Approved finding [R5](../_review/review-2026-12-22.md) from the independent review.

A taller open panel expands its flex wrapper beyond the centered trigger. Pointer events on transparent strips above/below that trigger keep the panel open and block video input after the pointer leaves both actual controls.

## Inlined context

`extension/src/viewer/DesktopRosterOverlay.module.css:10-17`; `extension/src/viewer/DesktopRosterOverlay.tsx:35-38`; `extension/src/viewer/DesktopRosterOverlay.test.tsx:38-41`; `spec.md:157-159`; `screens.md:38,108-109` (SCR-01/02/03).

Make the wrapper pointer-transparent and give only the actual trigger and panel interactive hit regions. Verify contiguous movement and exit into the transparent strip through browser CSS hit testing, including keyboard dismissal.

Use the existing module boundaries, accepted ADRs, and shared components/tokens. Re-read the cited source artifact where more detail or a contract change is needed.

## Data delta

No planned DB changes.

## API contract

Preserve the accepted OpenAPI and events contracts; implement the cited behavior through the normal entry points.

## Acceptance criteria

### AC-03

> **Given** a match roster has been confirmed for the channel's current match
>
> **When** a Viewer watches the channel on the desktop overlay without hovering over either team icon
>
> **Then** the Viewer sees one team icon on the left edge and one on the right edge of the video. Both team panels are closed, and the remainder of the video is unobstructed by the roster.

— `spec.md §5, AC-03, verbatim` · [source](../spec.md)

### AC-05

> **Given** two Viewers are watching the same channel during a current match and the interacting Viewer uses the desktop overlay
>
> **When** one Viewer hovers over either team icon, moves the pointer into the opened team panel, and then moves it outside the icon and panel
>
> **Then** that Viewer's team panel opens from the corresponding edge, stays open while the pointer is over the icon or panel, and closes when the pointer leaves both. The other Viewer's panel state is unaffected and both viewers are associated with the same current match.

— `spec.md §5, AC-05, verbatim` · [source](../spec.md)

## Checklist

- [ ] Make the wrapper pointer-transparent and give only the actual trigger and panel interactive hit regions. Verify contiguous movement and exit into the transparent strip through browser CSS hit testing, including keyboard dismissal.
- [ ] Reproduce the issue through its normal entry point, then make the regression test pass.
- [ ] Run the relevant repository tests, lint and build gates.

## Edge cases

A taller open panel expands its flex wrapper beyond the centered trigger. Pointer events on transparent strips above/below that trigger keep the panel open and block video input after the pointer leaves both actual controls.

## Definition of Done

- [ ] Actual desktop browser pointer hit testing demonstrates uninterrupted icon-to-panel movement, closure from either element into transparent video, and no interception outside the visible controls. Existing keyboard/independence tests remain green.
- [ ] Focused and applicable full regression gates are green.
