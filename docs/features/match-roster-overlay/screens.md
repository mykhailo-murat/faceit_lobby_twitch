---
status: draft
feature_size: "M"
tool: code
updated_at: "2026-12-20"
---

# Screens — match-roster-overlay

The canonical screen manifest defines visible states, interaction behavior, component reuse and acceptance coverage for the desktop Twitch video overlay, mobile Twitch extension and existing broadcaster configuration.

## Source

- **Tool:** code, with inline wireframes. `docs/design-system.md` is absent. The observed extension code and existing approved configuration manifest serve as the component and style inventory.
- **Inputs:** [UX flows and SCR inventory](ux-flows.md), [specification §5](spec.md#5-acceptance-criteria), [SAD §6](sad.md#6-runtime-view), [OpenAPI contract](contracts/openapi.yaml), [events contract](contracts/events.md), [ADR 0001](adr/0001-share-react-viewer-core-across-twitch-surfaces.md) and [ADR 0002](adr/0002-poll-channel-roster-state-every-three-seconds.md).
- **Style sources:** existing [shared CSS tokens](../../../extension/src/shared/styles/tokens.css), [ExtensionView](../../../extension/src/shared/ui/ExtensionView.tsx) and [channel configuration](../../../extension/src/config/ChannelConfiguration.tsx).
- **Existing configuration behavior:** approved [channel-link screen manifest](../channel-faceit-link/screens.md) and implemented code. SCR-07 summarizes the relevant existing states in this manifest for downstream tasks and regression review.

### Reusable UI inventory

| Component | Existing source | Reuse in this feature |
|---|---|---|
| ExtensionView | `extension/src/shared/ui/ExtensionView.tsx` | Preserve the configuration shell and compose the mobile content in a scoped full-width variant if needed. The title-only desktop placeholder is replaced by a transparent overlay. |
| StatusNotice | `extension/src/config/StatusNotice.tsx` | Reuse the notice/alert visual and semantic primitive in the viewer, sharing its styling without altering configuration rendering. |
| ChannelConfiguration | `extension/src/config/ChannelConfiguration.tsx` | Existing owner-only settings, unchanged screens and API behavior. |
| ProfileSearchForm | `extension/src/config/ProfileSearchForm.tsx` | Existing configuration search, validation and cancel behavior. |
| ProfileSummary | `extension/src/config/ProfileSummary.tsx` | Existing saved/preview nickname and public link display. |
| UnlinkConfirmationDialog | `extension/src/config/UnlinkConfirmationDialog.tsx` | Existing context-specific confirmation with safe cancel, focus and pending state. |
| Native button | Existing labelled HTML buttons in configuration | Use semantic buttons within the new edge and mobile compositions. Visible keyboard focus and programmatic expanded/selected state. |

### Shared viewer layout and interaction rules

- **Surface/host.** Entry `viewer.html` is the desktop video overlay. Planned `mobile.html` is the Twitch-hosted mobile webview in the chat area. Both use the shared authorized roster controller and explicit entry/platform mode (ADR 0001). Config remains `config.html`. Desktop root is transparent over the video and has no persistent title or opaque full-surface background. Only the visible icons, revealed panel or requested status may occupy video space. Make noninteractive transparent space pointer-pass-through where the host permits it, and verify that underlying video controls and native extension behavior remain usable in the hosted surface. Mobile uses its allotted extension area and never places a fixed overlay over the video.
- **Theme.** Reuse `--surface` (#18181b), `--text` (#f4f4f5), `--space`, `--font-family`, `--heading-size`, `--border` (#464649), `--accent` (#bf94ff), `--control-surface` (#303033), `--notice-surface` (#252529) and `--error-text` (#ffb4ab) from existing tokens. Icons use neutral dark controls and distinct source-team labels. Panels/lists use readable opaque dark surfaces. Linked player uses accent, bold weight and the visible text “Linked player” (not color alone). Render FACEIT strings only as text. Team name fallback is “Team 1” or “Team 2” when null. Source team labels do not change when in-game sides switch.
- **Data contract.** `GET /api/v1/channels/{channel_id}/match-roster` supplies an authorized current snapshot. State `available` and `temporarily_unavailable` with complete roster and positive `grace_remaining_ms` are the only renderable roster states. Display the ordered arrays intact (faction position 1 and 2, five unique names per team), highlighting the player whose ID exactly equals `linked_faceit_player_id`. All other variants clear open lists and roster choices. No team interaction performs an API read or updates service state. Never show internal IDs, stale/partial names, raw provider errors or a previous channel's state.
- **Refresh.** On entry, reload, reopen, restored host visibility or authorized context change perform an immediate read, then every three seconds while visible with one in-flight request and a three-second end-to-end deadline. Keep an already eligible snapshot and its valid local selection during an ordinary in-flight refresh, bounded by the existing grace timer and read deadline. Initial, reopened or changed context has no prior display. Clear displayed roster on failed read, invalid response, timeout, denied current context or obsolete authorization. Back off 429 using Retry-After. Abort/discard obsolete generation responses and stop polling when the host hides the viewer or mobile closes. Reevaluate visibility and eligibility from a successful current-generation read.
- **Identity/expiry.** Identity revision is the authorized channel, linked FACEIT player ID and match ID. On changed revision, loss of eligibility or host hide/close, clear every local selection before rendering new choices. Restore after expiry/invalidation with all lists closed. If same eligible match recovers during grace while the list is still valid, retain the local selection. Compute a conservative local deadline using remaining milliseconds from request start, reserving the 500 ms UI response budget for DOM update scheduling. Do not extend an existing interruption because a later failed poll or late response arrives. Clear exactly at or before deadline without waiting for next poll. Fresh confirmed recovery resets the interruption. Earlier terminal, changed link, newer confirmed match or trusted contradictory details wins immediately when read. Prevent an icon mounting under a stationary pointer after revision from opening the new roster until a fresh hover entry or deliberate keyboard activation.
- **Desktop geometry.** One compact icon at the left video edge and one at the right, vertically centered as the initial placement. Revealed panel enters from that same edge, contiguous with its trigger so moving the pointer into the panel keeps it open. Outer panel width is approximately 20% of the video/overlay width including its padding. Height fits the five rows and team identification, clamped within the available viewport. Use wrapping and vertical scroll if necessary so nicknames remain accessible without increasing panel width. Keep the opposite icon visible. Panel presence is governed by pointer within the trigger/panel region (or deliberate keyboard interaction). Pointer leave from both closes it. A fresh interaction on the opposite edge switches the active panel. Keyboard users can focus/activate the native trigger, read a labelled list, and leave or dismiss with Escape. Mouse hover must not become a sticky click selection. No desktop focus trap or large transparent hit target.
- **Mobile geometry.** Use available chat-area width with a compact heading “FACEIT teams” and two native, source-ordered touch selectors side-by-side when they fit, stacked in source order on narrow widths. Use comfortable tap targets (initial minimum height 44 CSS px) and readable wrapped labels. Both start closed. Tap a selector to reveal exactly one five-row list underneath, tap again or dismiss via “Close team list”, or tap the other selector to replace the list. Keep selectors accessible while a list is open. Use natural vertical scrolling within the extension area at constrained height. Closing/reopening is the host's lifecycle action and resets selection.
- **Status/accessibility.** Desktop temporary status appears only for an active native Twitch extension-menu highlight (`Twitch.ext.onHighlightChanged`), in a small top-center region that does not cover the edge triggers/panels. Mobile shows relevant status inline in the opened extension. End native highlight hides desktop status immediately without changing team selection. Ordinary absence/preparation/invalid roster has no desktop status panel or icons. Denied access also clears all protected content, with only a safe notice when the desktop native highlight is active or the mobile view is open. Use `StatusNotice` semantics for status/alert, announce meaningful state transitions once (avoid announcing every identical three-second poll), native button accessible labels and `aria-expanded` or selected indication, visible focus, text-wrapped names, and non-color-only active/linked cues.

The UI copy is English, matching existing extension entries. Wireframes show fixture names only. Screen and state decisions reuse the owner-confirmed UX and accepted architecture. Initial placement, compact status geometry, mobile target size and exact copy below are documented design defaults for review.

## Screens

### SCR-01 — Desktop viewer overlay

**Placement:** `viewer.html`, Twitch desktop video overlay. Main video area remains visually transparent except for two eligible edge icons, an open team panel (SCR-02/03), or the host-highlighted notice (SCR-06/08).

| State | Trigger / condition and visible behavior | Components | Source-ref |
|---|---|---|---|
| default | GET 200 available and authorized. Show source team 1 left and team 2 right, both panels closed (AC-01/03/04/13). | NEW: DesktopRosterOverlay, NEW: TeamEdgeTrigger | WF-01-A |
| default.grace | GET 200 temporarily_unavailable with eligible roster and positive grace. Retain both icons and still-valid selection. Offer status only through native highlight (AC-12b). | DesktopRosterOverlay, TeamEdgeTrigger, NEW: RosterStatus, StatusNotice | WF-01-A / WF-06-A |
| loading.authorization | Wait for current signed Twitch context on initial entry, auth change or restored visibility. No protected content (US-03/07). | DesktopRosterOverlay | WF-01-B |
| loading.snapshot | First, reopened or changed-context read pending. Keep video clear until eligible success (AC-04/09). | DesktopRosterOverlay | WF-01-B |
| loading.refresh | Regular poll pending on valid current snapshot. Keep choices and open list only within established eligibility/read deadlines. No spinner obscures video (ADR 0002). | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A / WF-02-A / WF-03-A |
| empty.unconfigured | GET 200 unconfigured. Hide choices and clear lists (AC-08/12). | DesktopRosterOverlay | WF-01-B |
| empty.no_match | GET 200 no_match, relevant terminal outcome or ordinary observation exhaustion. Clear all roster controls (AC-01b/06/07/12). | DesktopRosterOverlay | WF-01-B |
| empty.preparing | GET 200 preparing. No icons, no temporary status even if a pregame roster is known (AC-01b/02). | DesktopRosterOverlay | WF-01-B |
| empty.invalid_roster | GET 200 invalid_roster or trustworthy contradiction. Hide exact affected roster and any open list. No partial data (AC-11). | DesktopRosterOverlay | WF-01-B |
| error.provider | GET 200 temporarily_unavailable with null roster or unconfirmed candidate failure/exhaustion. Hide all roster data, show compact notice on native highlight only (AC-01b/12). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-01-B / WF-06-B |
| error.grace_expired | Local or server original grace reaches zero, or read loses eligibility. Clear choices and lists immediately without waiting for next poll (AC-12b). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-01-B / WF-06-B |
| error.read | 500 storage_read_failed, 503 authorization_unavailable, transport/parse/invalid snapshot or three-second deadline expiry. Hide prior roster, apply safe retry and status (ADR 0002, US-07). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-01-B / WF-06-C |
| error.rate_limit | 429 roster_rate_limited. Clear previous roster and observe Retry-After before retry (ADR 0007). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-01-B / WF-06-C |
| error.authorization | 401 invalid_token, 403 access_denied or invalid current context. Cancel old generation, clear roster, use SCR-08 (AC-09). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-08-A / WF-08-B |
| hidden | Twitch hides overlay or viewer leaves. Stop polling, clear selection/status and release hit regions (AC-05, ADR 0002). | DesktopRosterOverlay | WF-01-B |
| success.replaced | Authorized response confirms newer match or different linked player with eligible roster. Replace choices and start both lists closed (AC-07b/08). | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A |
| success.recovered | Valid recovery after hidden state starts both lists closed. Same identity recovered within still-valid grace keeps current hover/focus selection (AC-12b). | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A / WF-02-A / WF-03-A |
| validation | N/A: no user input or submission exists on the viewer read-only surface. Invalid response data is handled by error.read. | — | WF-01-B |

**WF-01-A — Eligible desktop, both lists closed**

```text
+--------------------------------------------------------------+
|                                                              |
|                                                              |
|[1]                  LIVE VIDEO                           [2]|
|                                                              |
|                                                              |
+--------------------------------------------------------------+
```

The numbered team glyphs identify the two source positions. Actual icons have accessible labels such as “Show Fixture Team 1 roster”, and are visible only while the complete roster remains eligible. Normal and grace-without-highlight share this layout. No full-area title or decoration.

**WF-01-B — Clear desktop video / hidden overlay**

```text
+--------------------------------------------------------------+
|                                                              |
|                                                              |
|                         LIVE VIDEO                           |
|                                                              |
|                                                              |
+--------------------------------------------------------------+
```

No icon, panel, heading or spinner appears in ordinary empty, waiting, terminal, invalid, denied or hidden states. The eligible requested notice is shown only in the compact state defined by SCR-06 or SCR-08.

### SCR-02 — Desktop first-team panel

**Placement:** left edge within SCR-01, anchored to the source-position-1 icon. First FACEIT team remains assigned to left regardless of gameplay side. One team title and exactly five ordered nicknames.

| State | Trigger / condition and visible behavior | Components | Source-ref |
|---|---|---|---|
| default | Eligible roster and fresh hover on left icon (or deliberate keyboard activation). Reveal first team from left with about one-fifth video width (AC-03b/05). | DesktopRosterOverlay, TeamEdgeTrigger, NEW: TeamRosterList | WF-02-A |
| default.grace | Same selected eligible match under positive original grace, preserve open left list while hover/focus remains valid (AC-12b). | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, RosterStatus | WF-02-A / WF-06-A |
| loading.refresh | Poll pending, same still-eligible match. Keep current list only until local grace/read deadline or invalidated state (ADR 0002). | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList | WF-02-A |
| default.hover_panel | Pointer moves from left icon into its contiguous panel. Keep it open and interactive (AC-05). | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList | WF-02-A |
| empty.closed | Pointer leaves both icon and panel, keyboard leaves/dismisses, or opposite edge interacted with. Close left list, keep icons when otherwise eligible (AC-05). | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A / WF-03-A |
| empty.invalidated | Link change, terminal, newer match, invalid roster or hidden host. Close and remove old names immediately. Show new choices closed if eligible (AC-06/07b/08/11). | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A / WF-01-B |
| error.provider | Temporary failure without eligible grace or original grace expires. Close and hide both team choices (AC-12/12b). | DesktopRosterOverlay, RosterStatus | WF-01-B / WF-06-B |
| error.read | 429, 500, 503, network/invalid snapshot/read deadline. Clear roster and list, show requested status only (ADR 0002/0007). | DesktopRosterOverlay, RosterStatus | WF-01-B / WF-06-C |
| error.authorization | Denied or obsolete current context. Clear roster and transition to SCR-08 (AC-09). | DesktopRosterOverlay, RosterStatus | WF-08-A / WF-08-B |
| success.recovered | Same eligible identity recovers within active grace and region remains active. Keep left list. After prior invalidation/reopen start at SCR-01 closed, require fresh interaction (AC-12b). | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList | WF-02-A / WF-01-A |
| validation | N/A: passive team inspection has no editable values or submission. | — | WF-02-A |

**WF-02-A — Open first-team panel**

```text
+-----------+--------------------------------------------------+
|           |                      LIVE VIDEO                   |
| Fixture T1|                                                  |
| FixtureP1 |                                                  |
| FixtureP2 |                                                  |
| [Linked]  |                                                  |
|[1] P3     |                                                [2]|
| FixtureP4 |                                                  |
| FixtureP5 |                                                  |
|           |                                                  |
+-----------+--------------------------------------------------+
   ~20%                 Remaining video and opposite icon
```

The left icon and panel form one contiguous hover boundary. Fixture player 2 is highlighted in the example. Show one actual team identity (provider name or “Team 1” fallback) and five plain-text nicknames, with “Linked player” visible on the matching row. Wrap long nicknames and keep all rows reachable if viewport height requires scroll. Visual panel is attached to the left icon and vertically centered/clamped. No unrelated stats, avatar or links.

### SCR-03 — Desktop second-team panel

**Placement:** right edge within SCR-01, mirrored relative to SCR-02 and sourced exclusively from team position 2. Both panels reuse the same list component and directional layout.

| State | Trigger / condition and visible behavior | Components | Source-ref |
|---|---|---|---|
| default | Eligible roster and fresh hover on right icon (or deliberate keyboard activation). Reveal second team from right with about one-fifth video width (AC-03b/05). | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList | WF-03-A |
| default.grace | Same eligible identity and positive remaining original grace. Preserve open right list while region remains valid (AC-12b). | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, RosterStatus | WF-03-A / WF-06-A |
| loading.refresh | Current snapshot remains eligible during pending refresh. No independent data request on hover. | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList | WF-03-A |
| default.hover_panel | Move from icon into its contiguous panel. Keep second-team list open while pointer stays in either (AC-05). | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList | WF-03-A |
| empty.closed | Leave both regions, keyboard leaves/dismisses or activate other edge. Close second-team panel, keep eligible icons (AC-05). | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A / WF-02-A |
| empty.invalidated | Terminal, link change, newer match, invalid roster or host hide. Remove old names and choices, new eligible identities start closed (AC-06/07b/08/11). | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A / WF-01-B |
| error.provider | Grace expired or unavailable no-roster state. Hide list and icons (AC-12/12b). | DesktopRosterOverlay, RosterStatus | WF-01-B / WF-06-B |
| error.read | 429, 500, 503, network, invalid snapshot or read deadline. Clear roster and offer requested safe status (ADR 0002/0007). | DesktopRosterOverlay, RosterStatus | WF-01-B / WF-06-C |
| error.authorization | Invalid or denied context. Clear protected presentation, transition to SCR-08 (AC-09). | DesktopRosterOverlay, RosterStatus | WF-08-A / WF-08-B |
| success.recovered | Eligible same match returns within grace and pointer/focus stays active: preserve right list. After invalidation or reopen return with both closed (AC-12b). | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList | WF-03-A / WF-01-A |
| validation | N/A: no input or submission in team inspection. | — | WF-03-A |

**WF-03-A — Open second-team panel**

```text
+--------------------------------------------------+-----------+
|                    LIVE VIDEO                    |           |
|                                                  | Fixture T2|
|                                                  | FixtureP6 |
|                                                  | FixtureP7 |
|[1]                                               | P8     [2]|
|                                                  | FixtureP9 |
|                                                  | FixtureP10|
|                                                  | [Linked]  |
|                                                  |           |
+--------------------------------------------------+-----------+
      Remaining video and opposite icon                ~20%
```

The same linked-player highlight appears only if the linked Player ID belongs to this team (fixture player 10 here illustrates a different linked channel). Wireframe text represents one actual team name and exactly five player rows. The right panel mirrors the left and is anchored to the right edge without reversing player order.

### SCR-04 — Mobile roster view

**Placement:** `mobile.html`, opened Twitch mobile extension within host's available chat area. No fixed video overlay. Shared authorized state is composed with a mobile layout and touch controls.

| State | Trigger / condition and visible behavior | Components | Source-ref |
|---|---|---|---|
| default | GET 200 available. Display two team selectors in source order, with neither list expanded (AC-01/03c/04/13). | NEW: MobileRosterView, ExtensionView, Native button | WF-04-A |
| default.grace | Temporarily unavailable but previous roster remains eligible with positive grace. Retain selectors or current selected list. Show temporary status inline (AC-12b). | MobileRosterView, ExtensionView, Native button, RosterStatus, StatusNotice | WF-04-A / WF-05-A / WF-06-D |
| loading.authorization | Extension opens or context changes and waits for verified Twitch authorization. Show “Checking Twitch authorization…” and no choices (US-03/07). | MobileRosterView, ExtensionView, StatusNotice | WF-04-B |
| loading.snapshot | Authorized first/reopen read pending. Show “Loading roster…” without selectors until eligible read (AC-04). | MobileRosterView, ExtensionView, StatusNotice | WF-04-B |
| loading.refresh | Regular authorized poll pending with current eligible state. Keep selectors/current list inside read and grace deadlines, no unnecessary loading flicker. | MobileRosterView, ExtensionView, Native button | WF-04-A / WF-05-A |
| empty.unconfigured | GET 200 unconfigured. Show “No FACEIT profile linked.” No selectors or list (AC-08/12). | MobileRosterView, ExtensionView, StatusNotice | WF-04-C |
| empty.no_match | GET 200 no_match, including confirmed terminal clear or no eligible current selection. Show “No current match.” (AC-06/07/12). | MobileRosterView, ExtensionView, StatusNotice | WF-04-C |
| empty.preparing | GET 200 preparing. Show “Waiting for gameplay.” This is an ordinary state, with no temporary failure treatment (AC-01b/02). | MobileRosterView, ExtensionView, StatusNotice | WF-04-C |
| empty.invalid_roster | GET 200 invalid_roster. Show “No eligible roster.” No partial player data (AC-11). | MobileRosterView, ExtensionView, StatusNotice | WF-04-C |
| error.provider | GET 200 temporarily_unavailable without roster or candidate verification exhausted. Show compact failure status, no choices (AC-01b/12). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-E |
| error.grace_expired | Local or server grace expires, earlier invalidity clears if relevant. Clear selectors/list, temporary status when failure remains (AC-12b). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-E / WF-04-C |
| error.read | 500 storage_read_failed, 503 authorization_unavailable or transport/invalid response/three-second deadline. Clear roster and show temporary roster read failure (ADR 0002, US-07). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-F |
| error.rate_limit | 429 roster_rate_limited. Hide roster and show safe retry guidance while backoff active (ADR 0007). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-F |
| error.authorization | 401, 403 or invalid context. Clear all protected content and show SCR-08 notice (AC-09). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-08-C |
| hidden | Mobile extension closed or host hides/unmounts view. Stop polling, clear selection, no extension content overlays stream (AC-05b/12). | MobileRosterView | WF-04-D |
| success.replaced | Newly eligible match/player revision. Both new team choices closed (AC-07b/08). | MobileRosterView, ExtensionView, Native button | WF-04-A |
| success.recovered | Authorized eligible recovery from hidden/invalid state starts closed. Same still-valid identity during grace can preserve selected list (AC-12b). | MobileRosterView, ExtensionView, Native button | WF-04-A / WF-05-A |
| validation | N/A: selectors choose prevalidated roster teams. No editable fields, form validation or mutation. | — | WF-04-A |

**WF-04-A — Open eligible mobile view, both lists closed**

```text
+------------------------------------+
| FACEIT teams                       |
|                                    |
| [Fixture Team 1] [Fixture Team 2]  |
|                                    |
+------------------------------------+
   Twitch mobile extension area
```

At narrow widths the buttons stack team 1 then team 2 without truncating the meaning of each label. The selector's accessible name conveys corresponding team, and both have `aria-expanded=false` until a user chooses one. A valid previous local list is represented by SCR-05, not by the initial state.

**WF-04-B — Initial waiting**

```text
+------------------------------------+
| FACEIT teams                       |
| Checking Twitch authorization…     |
|     or Loading roster…             |
+------------------------------------+
```

**WF-04-C — Ordinary empty states (choose one notice)**

```text
+------------------------------------+
| FACEIT teams                       |
| No current match.                  |
|                                    |
| (No selectors or player list.)     |
+------------------------------------+
```

The actual notice varies per row: unconfigured, preparing, no match or invalid roster. Do not display the parenthesized wireframe annotation.

**WF-04-D — Closed host surface**

```text
+------------------------------------+
|           STREAM VIDEO             |
+------------------------------------+
|          Twitch host content       |
|          (extension closed)        |
+------------------------------------+
```

Closing removes the extension content and status from its mobile host view. This diagram represents the host transition, not a new close-button overlay.

### SCR-05 — Mobile selected team list

**Placement:** within SCR-04 below both existing selectors. The team choice remains visible while one list is expanded. The selected list uses the same TeamRosterList content rules as desktop.

| State | Trigger / condition and visible behavior | Components | Source-ref |
|---|---|---|---|
| default | Tap team 1 while complete eligible roster visible. First selector active and expanded, reveal five first-team nicknames in source order (AC-03c). | MobileRosterView, ExtensionView, Native button, TeamRosterList | WF-05-A |
| default.second | Tap team 2 while eligible. Second selector active and expanded, reveal its five names and linked player where present (AC-03c). | MobileRosterView, ExtensionView, Native button, TeamRosterList | WF-05-B |
| default.grace | Selected eligible roster remains within fixed grace. Keep current list and show temporarily unavailable status inline (AC-12b). | MobileRosterView, ExtensionView, Native button, TeamRosterList, RosterStatus, StatusNotice | WF-05-A / WF-05-B / WF-06-D |
| loading.refresh | Next read in flight for same still-valid match. Keep list until read/grace deadline or eligibility change. | MobileRosterView, ExtensionView, Native button, TeamRosterList | WF-05-A / WF-05-B |
| success.switched | Tap the other selector. Replace list atomically in local view, never show both expanded (AC-03c/05b). | MobileRosterView, ExtensionView, Native button, TeamRosterList | WF-05-A / WF-05-B |
| empty.dismissed | Retap selected team or choose Close team list. Collapse the list only, leave both current selectors available (AC-05b). | MobileRosterView, ExtensionView, Native button | WF-04-A |
| empty.invalidated | Terminal outcome, newer latest match, effective link change, contradictory membership or invalid roster. Clear old list immediately. New eligible choices start closed or show ordinary hidden state (AC-06/07/07b/08/11). | MobileRosterView, ExtensionView, StatusNotice | WF-04-A / WF-04-C |
| error.provider | No eligible roster under temporary failure or original grace expires. Remove selectors and list, display status (AC-12/12b). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-E |
| error.read | 429/500/503, invalid/transport response or timeout. Hide choices/list, show safe inline status and backoff/read retry (ADR 0002/0007). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-F |
| error.authorization | Current context denied/invalid. Clear all protected content and transition to SCR-08 (AC-09). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-08-C |
| hidden | User closes extension or host hides view. Clear selection, stop polling and return to host (AC-05b). | MobileRosterView | WF-04-D |
| success.recovered | Same current eligible roster confirmed within still-valid grace preserves selection. After invalidation/reopen keep neither list expanded until a fresh tap (AC-12b). | MobileRosterView, ExtensionView, Native button, TeamRosterList | WF-05-A / WF-05-B / WF-04-A |
| validation | N/A: selection is local read-only interaction and cannot submit an external mutation. | — | WF-05-A |

**WF-05-A — First-team expanded**

```text
+------------------------------------+
| FACEIT teams                       |
| [Fixture Team 1 v] [Fixture Team 2]|
|                                    |
| FixturePlayer1                     |
| FixturePlayer2  [Linked player]    |
| FixturePlayer3                     |
| FixturePlayer4                     |
| FixturePlayer5                     |
|                                    |
| [Close team list]                 |
+------------------------------------+
```

**WF-05-B — Second-team expanded**

```text
+------------------------------------+
| FACEIT teams                       |
| [Fixture Team 1] [Fixture Team 2 v]|
|                                    |
| FixturePlayer6                     |
| FixturePlayer7                     |
| FixturePlayer8                     |
| FixturePlayer9                     |
| FixturePlayer10 [Linked player]    |
|                                    |
| [Close team list]                 |
+------------------------------------+
```

Active selector is visually differentiated by outline and expanded indicator as well as `aria-expanded=true`. Associate both selectors with the selected list region and use its actual team name as the accessible region label. The linked cue is conditional on matching linked Player ID (the second example illustrates a channel linked to that team). Keep DOM/text order identical to provider order. Both lists use noninteractive text rows, and local selection never changes any other viewer's list.

### SCR-06 — Compact unavailability status

**Placement:** desktop small non-blocking notice at the top center of the video overlay while native extension-menu highlight (`Twitch.ext.onHighlightChanged`) is active. Mobile inline within the opened extension, immediately after its compact heading and above any still-eligible selectors/list. This screen projects the status state, not the underlying roster selection.

| State | Trigger / condition and visible behavior | Components | Source-ref |
|---|---|---|---|
| default | Normal eligible match or ordinary absence/preparation/invalid roster. No temporary failure status. Mobile base copy comes from SCR-04 (AC-02/12). | RosterStatus, MobileRosterView | WF-06-G |
| hidden.desktop | Temporary failure present but native highlight inactive or ended. Hide notice immediately, retain actually eligible roster choices during grace if applicable (AC-12/12b). | DesktopRosterOverlay, RosterStatus | WF-01-A / WF-01-B |
| error.provider_grace.desktop | Native highlight begins while GET 200 temporarily_unavailable includes eligible complete roster and positive grace. Show concise temporary status and leave eligible choices active. Existing list state remains local (AC-12/12b). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-06-A |
| error.provider_no_roster.desktop | Native highlight active, 200 temporarily_unavailable with no roster or original grace expired. Show compact status without icons or list (AC-01b/12/12b). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-06-B |
| error.read.desktop | Current native highlight active with lost authorized read, invalid response, 500/503, client deadline or 429. Show safe EBS roster status / retry guidance, no roster (ADR 0002/0007). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-06-C |
| error.provider_grace.mobile | Open mobile view during eligible positive grace. Show inline provider status above selectors and any still-active list (AC-12b). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-D |
| error.provider_no_roster.mobile | Open mobile with unavailable state and null roster or expired grace. Render status only beneath heading, with no choices/lists (AC-12/12b). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-E |
| error.read.mobile | Open mobile on EBS read failure or 429. Show distinct temporary read guidance and backoff, no roster (ADR 0002/0007). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-06-F |
| loading.retry | Automatic verification/read retries while status condition remains. Preserve precise existing state and grace deadline. Do not add a blocking control or spinner (AC-01b/12b). | RosterStatus, StatusNotice | WF-06-A / WF-06-B / WF-06-C / WF-06-D / WF-06-E / WF-06-F |
| success.recovered | Current authorized read confirms available state. Clear notice on both surfaces, preserve a still-valid same-match selection or start closed after invalidation (AC-12b). | DesktopRosterOverlay, MobileRosterView, RosterStatus | WF-06-G |
| empty.cleared | Terminal, changed link or contradictory state removes old eligibility, show corresponding ordinary no-roster state or new eligible state. Do not keep the earlier provider message for an irrelevant match (AC-06/08/11/12b). | RosterStatus, MobileRosterView, DesktopRosterOverlay | WF-01-A / WF-01-B / WF-04-A / WF-04-C |
| hidden.mobile | Close mobile or host hide. Remove status and list, stop polling and restore only after authoritatively reopening. | MobileRosterView, RosterStatus | WF-04-D |
| validation | N/A: no text entry or manual provider retry action exists. Denied access uses distinct SCR-08. | — | WF-06-G |

**Copy contract**

| Reason | Visible copy | Roster |
|---|---|---|
| Provider information temporarily unavailable, positive eligible grace | “FACEIT roster verification is temporarily unavailable. Last confirmed roster is still available.” | Current choices/list only until fixed deadline or earlier invalidation. |
| Provider unavailable with no eligible roster or expired grace | “FACEIT roster is temporarily unavailable.” | Hidden. |
| EBS read failure, transport or invalid snapshot/response deadline | “Roster is temporarily unavailable.” | Hidden. |
| Local read limit (429) | “Roster is temporarily unavailable. Retrying after the read limit clears.” | Hidden, honor Retry-After. |

Status should be a compact text notice constrained to available width. No large modal, permanent spinner or manual match entry. No provider raw error, countdown that could imply extending grace, or disclosure of previous match identity.

**WF-06-A — Desktop highlight, eligible grace**

```text
+--------------------------------------------------------------+
|           [FACEIT roster verification unavailable]          |
|              [Last confirmed roster available]              |
|                                                              |
|[1]                    LIVE VIDEO                         [2]|
|                                                              |
+--------------------------------------------------------------+
```

Only while native highlight is active. Existing open edge panel may remain visible if still eligible.

**WF-06-B — Desktop highlight, no roster**

```text
+--------------------------------------------------------------+
|            [FACEIT roster temporarily unavailable]          |
|                                                              |
|                         LIVE VIDEO                           |
|                                                              |
+--------------------------------------------------------------+
```

**WF-06-C — Desktop highlight, current roster read failure**

```text
+--------------------------------------------------------------+
|               [Roster temporarily unavailable]              |
|        (Retry guidance for read limit if applicable)         |
|                         LIVE VIDEO                           |
+--------------------------------------------------------------+
```

The parenthesized instruction describes optional copy, not permanent content.

**WF-06-D — Open mobile, eligible grace**

```text
+------------------------------------+
| FACEIT teams                       |
| FACEIT roster verification is     |
| temporarily unavailable. Last      |
| confirmed roster is still available.|
| [Fixture Team 1] [Fixture Team 2]  |
| (selected list if still valid)     |
+------------------------------------+
```

**WF-06-E — Open mobile, no eligible roster**

```text
+------------------------------------+
| FACEIT teams                       |
| FACEIT roster is temporarily       |
| unavailable.                       |
+------------------------------------+
```

**WF-06-F — Open mobile, read error/limit**

```text
+------------------------------------+
| FACEIT teams                       |
| Roster is temporarily unavailable. |
| (Retry guidance if rate limited.)  |
+------------------------------------+
```

**WF-06-G — Normal status closed**

```text
Desktop: base SCR-01/02/03 only   Mobile: SCR-04/05 only
No temporary-unavailability notice on either normal surface.
```

### SCR-07 — Existing broadcaster configuration

**Placement:** `config.html`. Existing `ChannelConfiguration` layout, preview/confirmation and unlink dialog are reused. The roster overlay adds no configuration view, match ID input, enable/disable switch or enrollment management. The confirmed effective channel link continues to drive viewer roster selection on the next authorized read (AC-08/09/13).

| State | Trigger / condition and visible behavior | Components | Source-ref |
|---|---|---|---|
| default | Existing getChannelLink 200 linked. Show title, current nickname and public profile link, Change profile and Unlink, plus general testing enrollment notice. | ExtensionView, ChannelConfiguration, ProfileSummary, StatusNotice, Native button | WF-07-A |
| default.editing | Select Change profile, keep saved profile visible, show labelled nickname search and Cancel change. Cancel does not mutate (AC-08). | ExtensionView, ChannelConfiguration, ProfileSummary, ProfileSearchForm, StatusNotice | WF-07-B |
| loading.authorization | Checking Twitch authorization. No private content or actions while context is unresolved. | ExtensionView, ChannelConfiguration, StatusNotice | WF-07-C |
| loading.configuration | Owner-authorized initial/reopened GET or retry. Show “Loading channel configuration…” until known (existing channel contract). | ExtensionView, ChannelConfiguration, StatusNotice | WF-07-C |
| empty | getChannelLink 200 with link null. Show No FACEIT profile linked and nickname search. | ExtensionView, ChannelConfiguration, ProfileSearchForm, StatusNotice | WF-07-D |
| loading.lookup | Current preview request pending. Preserve saved card, show Checking FACEIT… and Cancel search. Disable repeat submission, allow editing/cancel and ignore stale results. | ExtensionView, ChannelConfiguration, ProfileSearchForm, ProfileSummary, StatusNotice | WF-07-B |
| default.preview_eligible | Existing preview 200 eligible. Show canonical profile summary, CS2 account linked and Confirm profile/Cancel. Proof remains in memory and bound to selected channel/player. | ChannelConfiguration, ProfileSearchForm, ProfileSummary, StatusNotice, Native button | WF-07-E |
| validation.preview_ineligible | Existing preview 200 ineligible or confirmation CS2 conflict (409 cs2_required). Show linked CS2 account required, disable confirmation and offer cancel/new lookup. | ChannelConfiguration, ProfileSearchForm, ProfileSummary, StatusNotice, Native button | WF-07-E |
| validation.lookup | Blank nickname, 400 invalid_nickname or 422 invalid_request. Show associated input correction message and preserve the effective saved link. | ChannelConfiguration, ProfileSearchForm, StatusNotice | WF-07-B |
| error.lookup | 404 profile_not_found, 502 provider_invalid_response, 503 provider_unavailable, 504 provider_timeout or transport failure. Show existing distinct guidance, preserve saved profile and allow deliberate new search. | ChannelConfiguration, ProfileSearchForm, StatusNotice | WF-07-B |
| error.provider_limit | 429 rate_limit_exceeded/provider_rate_limited. Show local/provider retry copy, respect Retry-After and keep confirmation/search unavailable while restricted. | ChannelConfiguration, ProfileSearchForm, StatusNotice | WF-07-B / WF-07-E |
| validation.selection_reset | Edit, new search, cancel, context/proof expiry or invalid preview clears selection and outdated result. A new proof is required before confirmation. | ChannelConfiguration, ProfileSearchForm, StatusNotice | WF-07-B / WF-07-D |
| loading.confirmation | confirmChannelLink PUT pending. Show Verifying and saving…, disable confirmation and conflicting controls. No optimistic roster reassignment. | ChannelConfiguration, ProfileSearchForm, ProfileSummary, StatusNotice, Native button | WF-07-E |
| success.saved | Confirmed PUT 200 after new or replacement/same-player confirmation. Show actual committed profile and Profile saved. Viewer follows effective saved link on next authorized snapshot. | ExtensionView, ChannelConfiguration, ProfileSummary, StatusNotice | WF-07-A |
| error.confirmation | Confirmed PUT rejection: invalid/expired proof or mismatched player clears selection and requests fresh search, CS2 conflict shows ineligible preview, provider/limit/storage failure displays existing retry guidance with effective saved link retained. | ChannelConfiguration, ProfileSearchForm, ProfileSummary, StatusNotice | WF-07-B / WF-07-E |
| default.unlink_dialog | Unlink selected for current displayed player. Modal asks “Unlink FACEIT profile?” with nickname, effect of removal, Cancel and Unlink profile. | ChannelConfiguration, UnlinkConfirmationDialog, Native button | WF-07-F |
| loading.unlink | Explicit confirmation sends DELETE for expected player. Dialog shows Removing link… and disables cancel/confirm. | ChannelConfiguration, UnlinkConfirmationDialog, StatusNotice | WF-07-F |
| success.unlinked | DELETE 200 link null or confirmed absence. Show Profile unlinked and unconfigured search. Viewer removes old roster on next successful current read (AC-08). | ExtensionView, ChannelConfiguration, ProfileSearchForm, StatusNotice | WF-07-D |
| error.stale_unlink | 409 stale_unlink with current_link. Display actual returned newer profile and fresh-confirmation guidance. Old intended removal does not occur. | ChannelConfiguration, ProfileSummary, StatusNotice | WF-07-A |
| error.unlink_failed | Known 422/500 failure. Close dialog, preserve last known effective link and offer new explicit unlink confirmation. | ChannelConfiguration, ProfileSummary, StatusNotice | WF-07-A |
| error.load | Initial/retry getChannelLink 500 or transport failure. Show safe status and Retry, no mutating controls before successful authorized read. | ExtensionView, ChannelConfiguration, StatusNotice, Native button | WF-07-C |
| loading.reconciliation | Lost/ambiguous PUT or DELETE response. No automatic mutation retry. Show previous result unknown, current configuration check and last known link with explicit label if available. | ExtensionView, ChannelConfiguration, ProfileSummary, StatusNotice | WF-07-G |
| default.reconciled | State GET succeeds after uncertain mutation. Show actual association/absence at read with persistent unknown previous-operation notice and Check again. Subsequent deliberate action uses reconciled state. | ChannelConfiguration, ProfileSummary, ProfileSearchForm, StatusNotice, Native button | WF-07-G |
| error.reconciliation | State GET fails after ambiguous mutation. Keep unknown-result message, last-known label if available and Check again. Block new protected actions until successful current state check. | ChannelConfiguration, ProfileSummary, StatusNotice, Native button | WF-07-G |
| error.authorization | 401 invalid_token, 403 access_denied or non-owner/mismatched context. Clear link/preview/proof/notice and prohibit all protected operations (AC-09). | ExtensionView, ChannelConfiguration, StatusNotice | WF-07-H |

The existing enrollment notice is identical for each saved association: “Live match tracking during testing requires manual enrollment.” It is not a per-profile assertion of tracking status. No additional roster controls appear in configuration. The currently committed Channel link is the single source of channel scoping. On successful replacement or unlink, existing desktop/mobile viewer sessions clear incompatible old lists on their next authorized snapshot. Known new eligible roster starts collapsed. Other channel associations remain independently selected. Cancellation or confirmed mutation failure does not change effective link. Unknown result is reconciled through the existing read flow, preserving the unknown earlier outcome even when current state is known.

**WF-07-A — Current linked profile and feedback**

```text
+------------------------------------------------+
| FACEIT channel configuration                   |
| [Profile saved / link changed / known error]   |
| Linked FACEIT profile                          |
| FixturePlayer        View FACEIT profile       |
| Live match tracking during testing requires   |
| manual enrollment.                             |
| [Change profile] [Unlink]                      |
+------------------------------------------------+
```

Feedback appears only when actionable state warrants it.

**WF-07-B — Change, lookup, pending or correction**

```text
+------------------------------------------------+
| FACEIT channel configuration                   |
| Linked FACEIT profile (if already saved)       |
| FixturePlayer        View FACEIT profile       |
| Live match tracking during testing requires   |
| manual enrollment.                             |
| Change profile                                 |
| FACEIT nickname                                |
| [ Enter nickname                  ] [Search]  |
| [Checking FACEIT… / error when applicable]      |
| [Cancel change]                                |
+------------------------------------------------+
```

Existing copy and controls from ChannelConfiguration/ProfileSearchForm remain in force: Cancel search while waiting, “Enter a valid FACEIT nickname.” for empty/invalid nickname, “No FACEIT profile found for this nickname.” for absent preview, separate local/provider limit and retry guidance, and “Search again to select a current profile.” on stale proof. Cancel change appears for replacement.

**WF-07-C — Waiting or initial load failure**

```text
+------------------------------------------------+
| FACEIT channel configuration                   |
| Checking Twitch authorization…                 |
| (or Loading channel configuration… / error)    |
| [Retry] (known load failure only)              |
+------------------------------------------------+
```

**WF-07-D — Effective absence**

```text
+------------------------------------------------+
| FACEIT channel configuration                   |
| Profile unlinked. (when just committed)        |
| No FACEIT profile linked.                      |
| FACEIT nickname                                |
| [ Enter nickname                  ] [Search]  |
+------------------------------------------------+
```

**WF-07-E — Inline preview and confirmation**

```text
+------------------------------------------------+
| Saved profile and search context if present    |
| Profile preview                                |
| FixtureReplacement   View FACEIT profile       |
| CS2 account linked                             |
| (or linked CS2 account required)               |
| [Confirm profile] [Cancel]                    |
| (Verifying and saving… / confirmation error)   |
+------------------------------------------------+
```

Existing preview, proof expiry, provider revalidation and confirmation semantics remain in force. Disable Confirm profile for ineligible or blocked state.

**WF-07-F — Contextual unlink dialog**

```text
+-------------------------------------------+
| Unlink FACEIT profile?                    |
| FixturePlayer                             |
| This channel will have no selected FACEIT |
| profile until you link one again.         |
| [Cancel] [Unlink profile]                 |
| (Removing link… when pending)             |
+-------------------------------------------+
```

Focus the safe Cancel button initially, trap modal focus within dialog and restore appropriately on close. Pending mutation blocks conflicting actions. Confirm the exact displayed Player ID.

**WF-07-G — Unknown outcome reconciliation**

```text
+------------------------------------------------+
| FACEIT channel configuration                   |
| The previous operation result is unknown.      |
| [Check again]                                  |
| Last known link / current link as established  |
| (Loading / unresolved error / actual state)    |
+------------------------------------------------+
```

Mutations unavailable while actual current state is unresolved. Once confirmed current state exists, normal settings controls are available while prior operation remains labelled unknown.

**WF-07-H — Existing owner access denial**

```text
+------------------------------------------------+
| FACEIT channel configuration                   |
| Configuration access denied. Only the Twitch  |
| channel owner can configure the FACEIT profile.|
+------------------------------------------------+
```

For missing/invalid authorization, existing copy is “Twitch authorization unavailable. Reopen the extension configuration to try again.” No private association is rendered.

### SCR-08 — Denied roster access

**Placement:** presentation of denied or invalid authorization context on each viewer surface. A desktop viewer can surface safe access feedback during native extension-menu highlight, and the opened mobile view shows safe inline feedback. No other channel's roster or configuration is visible.

| State | Trigger / condition and visible behavior | Components | Source-ref |
|---|---|---|---|
| default | Current context denied or invalid. Hide all choices and old names. Desktop shows no notice outside native highlight. Mobile opened shows safe denial (AC-09). | DesktopRosterOverlay, MobileRosterView, RosterStatus, StatusNotice | WF-08-A / WF-08-B / WF-08-C |
| error.invalid_context | 401 matches.invalid_token or missing/expired/invalid current Twitch context. Cancel old read generation, show “Twitch authorization unavailable.” when permitted and wait for fresh context or reopen. | DesktopRosterOverlay, MobileRosterView, RosterStatus, StatusNotice | WF-08-B / WF-08-C |
| error.forbidden | 403 matches.access_denied (role or signed-channel mismatch). Close any roster presentation and show “Roster access denied for this channel.” without revealing reasons involving another channel (AC-09). | DesktopRosterOverlay, MobileRosterView, RosterStatus, StatusNotice | WF-08-B / WF-08-C |
| error.unauthorized_action | Attempt cross-channel read or unauthorized mutation. No access and no state mutation. Existing owner endpoints deny non-owner action. Roster offers no mutation controls. If a separate attempted action is denied, do not replace an independently authorized current channel presentation with foreign data. If the current roster read failed, clear it (AC-09). | MobileRosterView, DesktopRosterOverlay, RosterStatus, StatusNotice | WF-08-A / WF-08-B / WF-08-C |
| loading.reauthorize | Fresh host context or reopen after denial. No previous roster while new authorization and snapshot pending. | DesktopRosterOverlay, MobileRosterView, StatusNotice | WF-01-B / WF-04-B |
| success.recovered | A valid successful authorized current-channel read returns applicable state. Clear denial and enter SCR-01/SCR-04 with lists initially closed if eligible, otherwise ordinary/temporary hidden state (US-03/07). | DesktopRosterOverlay, TeamEdgeTrigger, MobileRosterView, ExtensionView, Native button, RosterStatus | WF-01-A / WF-01-B / WF-04-A / WF-04-C |
| empty | Denied/invalid context has no eligible protected data, or host hide/close ends notice and polling. | DesktopRosterOverlay, MobileRosterView | WF-08-A / WF-04-D |
| validation | N/A: no credential entry, permission grant or configuration action is exposed by roster viewers. Host supplies signed authorization. | — | WF-08-C |

**WF-08-A — Desktop denied, native highlight inactive**

```text
+--------------------------------------------------------------+
|                                                              |
|                         LIVE VIDEO                           |
|                                                              |
+--------------------------------------------------------------+
```

**WF-08-B — Desktop denied, native highlight active**

```text
+--------------------------------------------------------------+
|             [Roster access denied for this channel]          |
|                         LIVE VIDEO                           |
+--------------------------------------------------------------+
```

Use the invalid-authorization copy instead when applicable. End native highlight and hide the notice.

**WF-08-C — Open mobile with denied context**

```text
+------------------------------------+
| FACEIT teams                       |
| Roster access denied for this      |
| channel.                           |
+------------------------------------+
```

Use the same safe invalid-authorization or denied-channel copy based on the current error. No link to another channel, alternate credential field, private configuration, profile proof, historical name or mutation controls. Recovery follows the current host context and authorized read.

## New components

The following components may live in `extension/src/viewer/` (or the shared UI folder for the shared list/notice as appropriate), using existing React conventions, CSS Modules and tokens. Register them in a design-system inventory when one is created. No design tool file is generated in code mode.

| Component | Why no existing primitive fits | Registered in design-system |
|---|---|---|
| DesktopRosterOverlay | The title-only ExtensionView is an opaque fit-content surface and cannot implement two edge hit zones, transparent video composition, contiguous hover panels and native-highlight-only status. This composition owns the desktop layout and interaction regions. | pending — inventory absent |
| TeamEdgeTrigger | Existing native buttons have no source-positioned compact icon or desktop hover/focus panel affordance. Compose a native button with accessible team label, expansion state and edge hit region. | pending — inventory absent |
| TeamRosterList | ProfileSummary shows one saved/preview profile and a link. Both desktop and mobile require a shared ordered five-row read-only roster, identity highlight and plain-text wrapping without profile-link controls. | pending — inventory absent |
| MobileRosterView | ExtensionView alone does not provide ordered two-selector touch interaction and local single expanded list in the host mobile area. Compose shell, native buttons, TeamRosterList and RosterStatus using existing tokens. | pending — inventory absent |
| RosterStatus | StatusNotice provides an accessible text notice but has no native desktop highlight/mobile host gating or derived roster-availability copy. Compose/reuse StatusNotice and expose the compact placement appropriate to the surface. | pending — inventory absent |

## Acceptance and contract-to-screen coverage

| Reference | Screens/states | Observable acceptance |
|---|---|---|
| AC-01 / US-01 | SCR-01 default, SCR-04 default | Complete eligible ongoing roster makes two choices available automatically. |
| AC-01b / US-01 | SCR-01 empty.preparing/error.provider, SCR-04 empty.preparing/error.provider, SCR-06 error.provider* | Bounded backend candidate retry, quiet preparation, failure notice on relevant surface, eligible recovery. No unconfirmed roster. |
| AC-02 / US-01 | SCR-01 empty.preparing, SCR-04 empty.preparing | Creation/readiness and roster before game start expose no choices. |
| AC-03 / US-02 | SCR-01 default | Left/right icons with panels closed and unmodified video outside controls. |
| AC-03b / US-02 | SCR-02 default, SCR-03 default | Correct edge, about 20% width, five names, stable order and linked-player cue. |
| AC-03c / US-02 | SCR-04 default, SCR-05 default/default.second/success.switched | Mobile selectors source order, one list selected, five nicknames and highlight. |
| AC-04 / US-03 | SCR-01 loading.snapshot/default, SCR-04 loading.snapshot/default | Join/reload/reopen immediate authorized read, lists initially closed. |
| AC-05 / US-04 | SCR-02/03 default.hover_panel/empty.closed, SCR-01 hidden | Hover contiguous region keeps panel open, leave both closes, other viewer unaffected. |
| AC-05b / US-04 | SCR-05 success.switched/empty.dismissed/hidden, SCR-04 default | Retap/dismiss/switch and host close/reopen reset only local viewer. |
| AC-06 / US-05 | SCR-01/04 empty.no_match, SCR-02/03/05 empty.invalidated | Current confirmed terminal clears existing and new viewer choices and lists even when later detail request fails. |
| AC-07 / US-05 | SCR-01/04 default or empty.no_match, SCR-02/03/05 empty.invalidated | Late or duplicate events cannot resurrect ended/superseded roster or clear newer eligible one. |
| AC-07b / US-05 | SCR-01/04 success.replaced, SCR-02/03/05 empty.invalidated | Newer confirmed eligible replaces old roster, new choices closed. Indeterminate chronology preserves current eligible identity. |
| AC-08 / US-06 | SCR-07 success.saved/success.unlinked/default.reconciled, SCR-01/04 success.replaced or empty/unconfigured, SCR-02/03/05 empty.invalidated | Current confirmed association controls all viewers of the channel, old profile notifications cannot restore it. Other channels remain independent. |
| AC-09 / US-07 | SCR-08 error.invalid_context/error.forbidden/error.unauthorized_action, SCR-07 error.authorization | Denied read/mutation without data leakage or state changes, no owner actions exposed to viewer. |
| AC-10 / US-07 | Backend rejection branch, SCR-01/04 default or actual current state | No viewer state change originates solely from a forged/malformed notification. No raw notification error is shown in the viewer. |
| AC-11 / US-07 | SCR-01/04 empty.invalid_roster, SCR-02/03/05 empty.invalidated | Relevant trusted contradictory details immediately invalidate roster, no partial names. |
| AC-12 / US-07 | SCR-01/04 ordinary empty states, SCR-06 error.provider_no_roster.desktop/mobile | Desktop quiet absence and native-highlight-only temporary status, mobile distinct ordinary/temporary display, closing returns to host. |
| AC-12b / US-07 | SCR-01/04 default.grace/error.grace_expired/success.recovered, SCR-02/03/05 default.grace/error.provider, SCR-06 grace/no-roster/recovered | Fixed original 60-second grace, repeated failure does not extend, earlier invalidation clears, same eligible identity recovers correctly. |
| AC-13 / US-07 | SCR-01/04 default, SCR-02/03/05 default, SCR-07 linked state | Independently linked channels receive applicable shared match order and their own linked-player highlight. |

| OpenAPI result | Screen state |
|---|---|
| 200 available | SCR-01/04 default or success.recovered/replaced, SCR-02/03/05 active while locally selected and still eligible |
| 200 temporarily_unavailable with eligible roster and grace | SCR-01/04 default.grace, SCR-02/03/05 default.grace, SCR-06 error.provider_grace.desktop/mobile |
| 200 unconfigured/no_match/preparing/invalid_roster | SCR-01/04 corresponding empty, SCR-02/03/05 empty.invalidated, SCR-06 empty.cleared |
| 200 temporarily_unavailable with null roster | SCR-01/04 error.provider or error.grace_expired, SCR-02/03/05 error.provider, SCR-06 error.provider_no_roster.desktop/mobile |
| 401 matches.invalid_token | SCR-08 error.invalid_context, SCR-01/04 error.authorization |
| 403 matches.access_denied | SCR-08 error.forbidden, SCR-01/04 error.authorization |
| 429 matches.roster_rate_limited | SCR-01/04 error.rate_limit, SCR-02/03/05 error.read, SCR-06 error.read.desktop/mobile with retry guidance |
| 500 matches.storage_read_failed / 503 matches.authorization_unavailable | SCR-01/04 error.read, SCR-02/03/05 error.read, SCR-06 error.read.desktop/mobile |
| Read transport failure, wrong shape or three-second deadline | Same error.read behavior, stale choices/list hidden and retry with a valid current context |
| FACEIT callback 204/400/401/413/422/429/503 | Backend-only intake outcomes. Viewer reads committed effective state only, never displays callback payload, authentication or admission errors. |
| Existing channel link contract, all operation outcomes | SCR-07 state table and existing components, effective saved association drives subsequent eligible snapshot. |

## Implementation and review checkpoints

- Verify transparent desktop noninteractive region and edge hit zones in the hosted Twitch overlay, including native highlight and visibility restoration. Measure ~20% width relative to actual video overlay viewport. Host-controlled mobile view availability/layout and status behavior need hosted verification per accepted UX/ADR.
- Verify all wireframes with narrow/wide viewport constraints, long nickname wrapping, focus visibility, non-color-only linked indication and independent viewer instances. Use synthetics, never real player data in fixtures.
- Exercise all API variants and errors above, including three-second hung read from previously healthy state, fixed local grace timer, failed repeated polls and safe response generation. A valid new roster appears with lists closed even if old pointer remains stationary, and local UI hover/tap or dismissal meets provisional p95 ≤ 500 ms. Viewer-state read target and end-to-end detection measurements remain in spec §6.
- Existing ChannelConfiguration, ProfileSearchForm, ProfileSummary, StatusNotice and UnlinkConfirmationDialog retain supported behavior and their channel-link API. Shared authorization and notice reuse require regression tests.
- Draft details for owner review: vertically centered edge icons/panels, compact top-center desktop notice and English copy, initial 44px mobile tap target, native keyboard behavior and the proposed component names. These implement already approved surface/UX decisions without adding new user-facing scope.
