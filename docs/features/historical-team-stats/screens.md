---
status: draft
feature_size: "S"
tool: code
updated_at: "2026-12-26"
---

# Screens — historical-team-stats

## Source

The [design system](../../design-system.md) uses inline Markdown wireframes. The [approved concept](../../design-concepts/historical-team-stats.png) shows overlay placement, panel proportions and mobile navigation. [Specification §5–6](spec.md), [UX flows](ux-flows.md), [SAD §6](sad.md) and the [HTTP contract](contracts/openapi.yaml) define the screen behavior. Use the host surface to choose desktop or mobile. Use shared CSS tokens for colors, typography and spacing.

**Player card reference.** Use the [owner's FACEIT room screenshot](../../design-concepts/faceit-room-player-card.png) as the primary reference for each card on desktop and mobile. The original measures 503 × 246 px. Use its proportions as a guide, with the extension's own styling. The generated concept guides the surrounding Twitch layout.

## Shared behavior

- **Publication.** Read `getChannelStatsPublication` on entry and every three seconds with one request in flight. A candidate leaves the current view intact. A new confirmed match clears the previous selection and cards as soon as observed. Show one loading notice until all ten outcomes are final. Offer both teams together, initially closed. A substitution, return, cancellation or completion preserves the frozen lineup and both choices, including for new viewers. AC-01, AC-06, AC-06b.
- **Selection.** Read only the chosen team with `getChannelTeamStats` using the channel, link token, match ID, generation and team position. Cache verified results within that context and authorization generation. Allow one outstanding read per selection. On switch, dismissal or host hide, invalidate the old selection and ignore late results. Reopening requires fresh selection. A stationary pointer cannot reopen a panel after a context change. AC-04, AC-05, AC-09.
- **Identity.** A link change clears all previous profile data and pending results. A channel change, expired grant, 401 or 403 clears protected content immediately and routes to SCR-08. A stale selection rejected with 403 requires a fresh authorized publication read. Never carry a selection to a new context. AC-06, AC-10.
- **Errors.** For 429, honor Retry-After before retrying. For 500, retain verified cards only while access and the same published snapshot remain valid. For 503, hide protected content until authorization succeeds. An invalid payload cannot replace verified data. Show an inline alert and announce transitions once. Missing individual fields in a successful response remain part of the card.
- **Timing.** Across ten concurrent viewers, measure p95 from hover or tap to five visible cards and from dismissal to closure. Both targets are at most 500 ms for a published snapshot. Measure p95 from new confirmation to removal of old cards in open sessions against 10 seconds. Clear immediately on link or access change.

## Shared player cards

Keep the card compact, with a dark surface, rounded corners and subtle dividers. Place the avatar at the upper left beside the flag, bold nickname, Elo and skill level. Put the map grid beneath the profile, with each short name, match count and average Rating grouped together. Aim for four maps per row at the reference width. Wrap on narrower surfaces.

Place the lifetime Matches counter in its own lower-left column. Align the Last 30 matches heading and the five recent results above the metric strip, with the newest result at the right. Use readable W/L/D/— labels alongside color. Align values above labels and show contributing counts. Preserve the Linked player marker where applicable. The screenshot's role, badges and rank are illustrative. Use only the fields available in the contract.

SCR-02, SCR-03 and SCR-05 use TeamRosterList with five ordered instances of NEW: PlayerStatsCard. Use the supplied team name or Team 1 / Team 2. Preserve the profile header, recent results, map breakdown and separate statistics strip in every card. Wrap long names and metrics. All fields are readable without a second interaction. Scroll the list vertically when needed.

```text
CARD-A  Complete example
[Avatar]  [Flag] TestPlayer2  [Linked player]    Elo 1500   Level 7
          Last 30 days    Map · matches · Rating (n)
          DUS 16 1,66 (14)    MAP 0 — (0)    [remaining pool maps]
-------------------------------------------------------------------
Matches  | Last 30 matches                        L   W   —   D   W
140      | 53 %     1,15    +0,86 %   17/16/5      1,07   1,12   85,6
         | Wins     Rating  Swing     K/D/A        K/D    K/R    ADR
         | n 30     n 28    n 27      n 30/30/29   n 30   n 29   n 30

CARD-B  Partial history
[Avatar]  [Flag] TestPlayer3                     Elo 1500   Level 7
          Last 30 days    Map · matches · Rating (n)
          DUS — — (—)         [remaining pool maps]
-------------------------------------------------------------------
Matches  | Last 30 matches                                W   —   L
(CS2)    | —        —       —         —/—/—        —      —      —
120      | Wins     Rating  Swing     K/D/A        K/D    K/R    ADR
```

| Condition | Rendering rule | Source |
|---|---|---|
| Linked identity | Highlight only the matching FACEIT player ID with accent and visible Linked player text. Omit the marker for the other team or a nickname-only match. | AC-03, SAD US-02 |
| Complete or short history | Use the newest 30 distinct completed CS2 matches through the frozen start, or all matches in a confirmed shorter history. Show up to five newest results oldest first. Preserve unknown positions as —. | AC-02, AC-07 |
| Interrupted or failed history | Keep all five names and independently verified fields. An incomplete window cannot establish a short sample. Use — for unknowns and preserve measured zeros. Show — when no results are verified. | AC-06b, AC-07, AC-08 |
| Lifetime count | Add verified CS2 and CS:GO totals. If only CS2 is verified, label it Matches (CS2). Otherwise show Matches —. | AC-01, SAD US-01 |
| Summary | Weight each contributing match equally. Wins uses known outcomes. Average K/D/A components separately and exclude undefined ratios. Use official Rating and Swing only. Show each count, including separate K/D/A counts. Zero contributors yield —. Use whole percentages for Wins, integers for K/D/A, two decimal places for Rating, signed Swing and ratios, one for ADR and decimal commas. | AC-01, AC-08, SAD §8 |
| Map pool | Show every map in frozen order for the inclusive 30 days ending at the same start. Count all completed CS2 games independently of the 30-match limit. Show the short name, count, mean Rating and rating sample count. Show 0 and — for a verified unplayed map. Use — for unknown counts. | AC-11, AC-08 |

## Screens

### SCR-01 — Desktop viewer overlay

| State | Trigger / condition | Components | Source-ref |
|---|---|---|---|
| default | Authorized published snapshot. Show two collapsed, named triggers at the vertical midpoint of opposite video edges. AC-01, AC-06. | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A |
| loading.entry | Await the first authorized read. Keep the video clear. | DesktopRosterOverlay | WF-01-B |
| loading.match | Publication loading. Show one compact status above the video with no team controls. AC-01, AC-06. | DesktopRosterOverlay, StatusNotice | WF-01-C |
| empty | Absent publication or hidden host. Remove controls and notices. AC-06. | DesktopRosterOverlay | WF-01-B |
| success.published | Both teams become available together. Require fresh hover or keyboard activation. AC-01. | DesktopRosterOverlay, TeamEdgeTrigger | WF-01-A |
| error | Publication 429 or 500. Show retry or unavailable status during native Twitch highlight. Keep controls only for a verified current snapshot. | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-01-D |
| error.access | 401, 403, 503 or invalidated channel. Clear the overlay and use SCR-08. AC-10. | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-01-B |
| validation | N/A: read-only triggers accept no form input. | N/A | N/A |

```text
WF-01-A   [1]                 video                    [2]
WF-01-B                       video
WF-01-C               Preparing team statistics…
WF-01-D               Statistics temporarily unavailable.
          [1]           video if verified              [2]
```

### SCR-02 — Desktop first-team panel

| State | Trigger / condition | Components | Source-ref |
|---|---|---|---|
| default | Hover or activate the left trigger for position 1. Show the selected team only. AC-01, AC-03, AC-04. | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, NEW: PlayerStatsCard | WF-02-A |
| loading | Team read pending. Reserve five card positions. Show names only when verified for this exact selection. AC-01, SAD §6. | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, NEW: PlayerStatsCard, StatusNotice | WF-02-B |
| success.complete | Five final cards in roster order. Apply CARD-A and the shared rules. AC-01, AC-02, AC-11. | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, NEW: PlayerStatsCard | WF-02-A |
| success.partial | Short history or unavailable fields. Keep five names and all metric slots. Apply CARD-B where needed. AC-07, AC-08. | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, NEW: PlayerStatsCard | WF-02-A |
| success.retained | Same publication after substitution, match end or cancellation. Keep the current selection. AC-06, AC-06b. | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, NEW: PlayerStatsCard | WF-02-A |
| default.switch | Activate the opposite trigger. Close this panel and open SCR-03. Discard the former response. AC-05, AC-09. | DesktopRosterOverlay, TeamEdgeTrigger, StatusNotice | WF-02-B |
| empty.closed | Leave both the trigger and panel, move focus outside or press Escape. Return to SCR-01. AC-05, AC-09. | DesktopRosterOverlay, TeamEdgeTrigger | WF-02-C |
| empty.reset | New match or link change. Clear cards and return to publication state. AC-06. | DesktopRosterOverlay, TeamEdgeTrigger, StatusNotice | WF-02-C |
| error | 429 or 500. Show an inline alert. Keep verified cards only for a valid matching snapshot. Otherwise show the alert alone. | DesktopRosterOverlay, TeamEdgeTrigger, StatusNotice, TeamRosterList, NEW: PlayerStatsCard | WF-02-D |
| error.access | 401, 403, 503 or channel change. Clear the panel and go to SCR-08. AC-10. | DesktopRosterOverlay, TeamEdgeTrigger, RosterStatus | WF-02-C |
| validation | N/A: team selection has no editable fields. | N/A | N/A |

```text
WF-02-A  [1] [Team 1 | cards 1–5]     video     [2]
          [1]  Team 1
               1  Player card
               2  Player card  Linked player
               3  Player card
               4  Player card
               5  Player card
WF-02-B  [1] [Team 1 | Loading statistics… | five slots]     video     [2]
WF-02-C  SCR-01  Closed, loading or cleared according to context
WF-02-D  [1] [Team 1 | Statistics unavailable. | verified cards if valid]     video     [2]
```

### SCR-03 — Desktop second-team panel

| State | Trigger / condition | Components | Source-ref |
|---|---|---|---|
| default | Hover or activate the right trigger for position 2. Show the selected team only. AC-01, AC-03, AC-04. | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, NEW: PlayerStatsCard | WF-03-A |
| loading | Team read pending. Reserve five card positions. Show names only when verified for this exact selection. AC-01, SAD §6. | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, NEW: PlayerStatsCard, StatusNotice | WF-03-B |
| success.complete | Five final cards in roster order. Apply CARD-A and the shared rules. AC-01, AC-02, AC-11. | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, NEW: PlayerStatsCard | WF-03-A |
| success.partial | Short history or unavailable fields. Keep five names and all metric slots. Apply CARD-B where needed. AC-07, AC-08. | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, NEW: PlayerStatsCard | WF-03-A |
| success.retained | Same publication after substitution, match end or cancellation. Keep the current selection. AC-06, AC-06b. | DesktopRosterOverlay, TeamEdgeTrigger, TeamRosterList, NEW: PlayerStatsCard | WF-03-A |
| default.switch | Activate the opposite trigger. Close this panel and open SCR-02. Discard the former response. AC-05, AC-09. | DesktopRosterOverlay, TeamEdgeTrigger, StatusNotice | WF-03-B |
| empty.closed | Leave both the trigger and panel, move focus outside or press Escape. Return to SCR-01. AC-05, AC-09. | DesktopRosterOverlay, TeamEdgeTrigger | WF-03-C |
| empty.reset | New match or link change. Clear cards and return to publication state. AC-06. | DesktopRosterOverlay, TeamEdgeTrigger, StatusNotice | WF-03-C |
| error | 429 or 500. Show an inline alert. Keep verified cards only for a valid matching snapshot. Otherwise show the alert alone. | DesktopRosterOverlay, TeamEdgeTrigger, StatusNotice, TeamRosterList, NEW: PlayerStatsCard | WF-03-D |
| error.access | 401, 403, 503 or channel change. Clear the panel and go to SCR-08. AC-10. | DesktopRosterOverlay, TeamEdgeTrigger, RosterStatus | WF-03-C |
| validation | N/A: team selection has no editable fields. | N/A | N/A |

```text
WF-03-A  [1]     video     [Team 2 | cards 1–5] [2]
          [2]  Team 2
               1  Player card
               2  Player card
               3  Player card
               4  Player card
               5  Player card
WF-03-B  [1]     video     [Team 2 | Loading statistics… | five slots] [2]
WF-03-C  SCR-01  Closed, loading or cleared according to context
WF-03-D  [1]     video     [Team 2 | Statistics unavailable. | verified cards if valid] [2]
```

For SCR-02 and SCR-03, anchor the panel to its trigger with no pointer gap. Keep the opposite trigger visible. Target 40% of video width including padding and verify 38–42% in desktop screenshots. Center vertically, constrain height to the video and allow vertical scrolling. The rest of the video stays interactive. Keep the panel open while the pointer or keyboard focus moves inside. Use visible focus, named buttons and `aria-expanded`. The linked marker in WF-02-A is illustrative. Either team can contain the linked player.

### SCR-04 — Mobile roster view

| State | Trigger / condition | Components | Source-ref |
|---|---|---|---|
| default | Open extension with an authorized published snapshot. Show both team buttons, neither expanded. AC-01, AC-04. | ExtensionView, MobileRosterView | WF-04-A |
| loading.entry | Await authorization or the first publication read. | ExtensionView, MobileRosterView, StatusNotice | WF-04-B |
| loading.match | Show one notice until all ten outcomes are final. AC-01, AC-06. | ExtensionView, MobileRosterView, StatusNotice | WF-04-C |
| empty | Absent publication. Show brief status. Hide the view when the host closes it. AC-06. | ExtensionView, MobileRosterView, StatusNotice | WF-04-D |
| success.published | Offer both teams together. Tap either to open SCR-05. AC-04. | ExtensionView, MobileRosterView | WF-04-A |
| error | 429 or 500. Show an inline alert and keep buttons only for a verified current publication. | ExtensionView, MobileRosterView, RosterStatus, StatusNotice | WF-04-E |
| error.access | 401, 403, 503 or changed channel. Clear choices and use SCR-08. AC-10. | ExtensionView, MobileRosterView, RosterStatus, StatusNotice | WF-04-F |
| validation | N/A: the viewer submits no form. | N/A | N/A |

```text
WF-04-A  FACEIT teams
          [Team 1]   [Team 2]
WF-04-B  FACEIT teams
          Checking Twitch authorization… / Loading statistics…
WF-04-C  FACEIT teams
          Preparing team statistics…
WF-04-D  FACEIT teams
          No confirmed match.
WF-04-E  FACEIT teams
          Statistics temporarily unavailable.
          [Team 1]   [Team 2]   if verified
WF-04-F  SCR-08  No team choices
```

### SCR-05 — Mobile selected team

| State | Trigger / condition | Components | Source-ref |
|---|---|---|---|
| default | Tap a team button. Show the selected team only. AC-01, AC-03, AC-04. | ExtensionView, MobileRosterView, TeamRosterList, NEW: PlayerStatsCard | WF-05-A |
| default.scroll | Scroll vertically to the fifth card with both team controls reachable. AC-04. | ExtensionView, MobileRosterView, TeamRosterList, NEW: PlayerStatsCard | WF-05-A |
| loading | Team read pending. Reserve five card positions. Show names only when verified for this exact selection. AC-01, SAD §6. | ExtensionView, MobileRosterView, TeamRosterList, NEW: PlayerStatsCard, StatusNotice | WF-05-B |
| success.complete | Five final cards in roster order. Apply CARD-A and the shared rules. AC-01, AC-02, AC-11. | ExtensionView, MobileRosterView, TeamRosterList, NEW: PlayerStatsCard | WF-05-A |
| success.partial | Short history or unavailable fields. Keep five names and all metric slots. Apply CARD-B where needed. AC-07, AC-08. | ExtensionView, MobileRosterView, TeamRosterList, NEW: PlayerStatsCard | WF-05-A |
| success.retained | Same publication after substitution, match end or cancellation. Keep the current selection. AC-06, AC-06b. | ExtensionView, MobileRosterView, TeamRosterList, NEW: PlayerStatsCard | WF-05-A |
| default.switch | Tap the other team. Reset scroll to the first card. Discard the former response. AC-05, AC-09. | ExtensionView, MobileRosterView, StatusNotice | WF-05-B |
| empty.closed | Tap the active team or Close team list. Restore focus to the selected button in SCR-04. AC-05, AC-09. | ExtensionView, MobileRosterView | WF-05-C |
| empty.reset | New match or link change. Clear cards and return to publication state. AC-06. | ExtensionView, MobileRosterView, StatusNotice | WF-05-C |
| error | 429 or 500. Show an inline alert. Keep verified cards only for a valid matching snapshot. Otherwise show the alert alone. | ExtensionView, MobileRosterView, StatusNotice, TeamRosterList, NEW: PlayerStatsCard | WF-05-D |
| error.access | 401, 403, 503 or channel change. Clear the panel and go to SCR-08. AC-10. | ExtensionView, MobileRosterView, RosterStatus | WF-05-C |
| validation | N/A: team selection has no editable fields. | N/A | N/A |

```text
WF-05-A  FACEIT teams
          [Team 1 selected]  [Team 2]
          Team 1
          1  Player card
          2  Player card   Linked player
          3  Player card
          4  Player card
          5  Player card
          [Close team list]
WF-05-B  [Team 1]  [Team 2 selected]
          Loading statistics…   five reserved positions
WF-05-C  SCR-04  Closed, loading or cleared according to context
WF-05-D  [Team 1 selected]  [Team 2]
          Statistics unavailable.
          Verified cards if valid
          [Close team list]
```

### SCR-08 — Denied roster access

| State | Trigger / condition | Components | Source-ref |
|---|---|---|---|
| default | Access expired or channel changed. Clear cards, team controls, selection and pending results before rendering any notice. AC-10. | RosterStatus, StatusNotice | WF-08-A |
| loading | Check the replacement authorization. Ignore all prior responses. AC-10. | ExtensionView, MobileRosterView, StatusNotice | WF-08-B |
| empty | Hidden host or desktop without native highlight. Keep the surface clear. | RosterStatus | WF-08-C |
| error | 401 or 403. Show a safe authorization or access notice. No channel or player details. AC-10. | RosterStatus, StatusNotice | WF-08-A |
| error.unavailable | 503. Show temporary authorization failure until access can be verified. | RosterStatus, StatusNotice | WF-08-D |
| success | Fresh authorized context. Read publication and return to SCR-01 or SCR-04 with no selection. AC-10. | DesktopRosterOverlay, MobileRosterView | WF-08-E |
| validation | N/A: authorization comes from Twitch. | N/A | N/A |

```text
WF-08-A  Twitch authorization unavailable. / Roster access denied for this channel.
WF-08-B  Checking Twitch authorization…
WF-08-C  Clear surface
WF-08-D  Authorization temporarily unavailable.
WF-08-E  SCR-01 or SCR-04  No selection
```

Display notices inline in the open mobile extension or in the desktop top-center region during native Twitch highlight. Ending the highlight hides the notice. Never expose protected data in an access message.

## New components

| Component | Why no existing primitive fits | Registered in design-system |
|---|---|---|
| NEW: PlayerStatsCard | TeamRosterList provides ordered names and the linked marker. Profile details, recent outcomes, map rows and per-metric counts need a shared card inside each list item. | pending |
