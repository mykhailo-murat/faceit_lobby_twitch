---
status: Living
tool: code
figma_file: ""
pen_file: ""
updated_at: "2026-12-26"
---

# Design system — faceit-lobby-twitch

## Platform posture

- **Posture:** responsive-both. Desktop and mobile viewers share the same information and use the interaction native to their Twitch surface.
- **Device classes:** desktop video overlay and mobile extension. Use the host surface to choose the interaction. The project has no shared width breakpoint.

## Design tool

- **Tool:** code. Store Markdown wireframes in each feature's screens.md with references to the components they use.
- **Library location:** the React components in extension/src. Shared primitives live in shared/ui. Feature-specific components live in viewer and config.

## Token source

Use shared variables from [tokens.css](../extension/src/shared/styles/tokens.css) in CSS Modules. Add reusable values to the token source when needed.

- **Colors:** surface, text, border, accent, control-surface, notice-surface and error-text in `extension/src/shared/styles/tokens.css:2`.
- **Spacing / sizing:** space and heading-size in `extension/src/shared/styles/tokens.css:4`. Keep component-specific dimensions in the corresponding CSS Module.
- **Typography:** font-family and heading-size in `extension/src/shared/styles/tokens.css:5`.

## Component inventory

| Component | Source | States | Notes |
|---|---|---|---|
| ExtensionView | `extension/src/shared/ui/ExtensionView.tsx:5` | Default, fill | Titled extension surface |
| StatusNotice | `extension/src/shared/ui/StatusNotice.tsx:4` | Status, error | Inline status or alert |
| DesktopRosterOverlay | `extension/src/viewer/DesktopRosterOverlay.tsx:12` | Hidden, team choices, open panel | Keeps the rest of the video interactive |
| TeamEdgeTrigger | `extension/src/viewer/TeamEdgeTrigger.tsx:5` | Collapsed, expanded, focused | Named team button with expanded state |
| MobileRosterView | `extension/src/viewer/MobileRosterView.tsx:19` | Hidden, pending, empty, team choices, selected | Retains team choices while the list is open |
| PlayerStatsCard | `extension/src/viewer/PlayerStatsCard.tsx` | Complete, partial, linked | Shared player profile, map activity and historical metrics |
| TeamRosterList | `extension/src/viewer/TeamRosterList.tsx:8` | Team list, linked-player highlight | Shared roster order and naming |
| RosterStatus | `extension/src/viewer/RosterStatus.tsx:6` | Hidden, unavailable, denied, retrying | Respects host visibility |
| ChannelConfiguration | `extension/src/config/ChannelConfiguration.tsx:52` | Search, linked, pending, error | Broadcaster profile management |
| ProfileSearchForm | `extension/src/config/ProfileSearchForm.tsx:5` | Ready, pending, disabled, error | Search and cancellation |
| ProfileSummary | `extension/src/config/ProfileSummary.tsx:4` | Resolved profile | Profile identity for configuration |
| UnlinkConfirmationDialog | `extension/src/config/UnlinkConfirmationDialog.tsx:6` | Confirmation, pending | Focus starts on cancellation |

## Interaction & writing conventions

- **Errors:** show an inline alert near the affected action. Keep verified information visible when a separate field fails.
- **Empty states:** use short status text on mobile. Keep the desktop video clear when no roster is eligible.
- **Loading:** show progress locally. Keep known player names visible during statistics retrieval.
- **Validation:** check on submission and associate the message with the field. Prevent duplicate submissions while pending.
- **Microcopy:** use brief, direct English labels. Give controls accessible names and pair visual highlights with text.
- **Navigation:** preserve focus and keyboard activation for desktop team controls. Keep mobile team choices reachable while scrolling.
