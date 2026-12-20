---
status: draft
feature_size: "M"
updated_at: "2026-12-20"
---

# UX flows — match-roster-overlay

> Sources — [clarified specification](./spec.md), [feature glossary](./CONTEXT.md), [project glossary](../../../CONTEXT.md), [existing configuration flows](../channel-faceit-link/ux-flows.md).

## Platform decisions

- **Posture — responsive-both.** Owner-confirmed extension of the previous desktop scope. Desktop viewers use the Twitch video overlay with pointer-driven team panels. Mobile viewers use the Twitch mobile extension view in the chat area with touch-driven team selection. Broadcaster configuration reuses the existing desktop experience.
- On desktop, the two team icons appear in an eligible current match and the associated panel remains open while the pointer is over the icon or panel. On mobile, opening the extension presents two team selectors, with neither team list initially selected. Tapping one reveals its player list, tapping it again or dismissing the list returns to the selectors, and tapping the other switches the list. Both surfaces preserve FACEIT team order and highlight the linked profile.
- The extension is hidden outside an eligible current match on desktop. When FACEIT is unavailable, use the native Twitch extension menu highlight to reveal the compact status. On mobile, the viewer explicitly opens the extension and sees any relevant no-match or temporary-unavailability state in that view. A valid existing roster may remain accessible during the specified 60-second failure grace interval.
- Twitch controls may hide the desktop overlay while the viewer pauses or minimizes it, or while the host temporarily suppresses extensions. When the viewer reopens the extension or returns to a visible session, show the current eligible roster with team lists closed. A new mobile session also begins without a selected team. The hosted behavior must be verified during acceptance.
- Platform evidence — Twitch documents the [video overlay visibility and native extension-menu highlight](https://dev.twitch.tv/docs/extensions/reference/#onhighlightchanged), [desktop overlay interaction constraints](https://dev.twitch.tv/docs/extensions/designing/#video-overlay-extensions), [mobile extension front-end support](https://dev.twitch.tv/docs/extensions/building#mobile-support) and [mobile chat-area presentation](https://dev.twitch.tv/docs/api/reference/extensions/#get-extensions). Verify the concrete hosted entry and status interaction on the supported desktop and mobile Twitch clients; platform documentation establishes the available surfaces, not a completed hosted test.
- `docs/design-system.md` is absent. The flows assume code-mode and leave component choices and visual details to `screens`. The formal surface declaration and implementation strategy belong to `design`.

## Screen inventory

| ID | Screen | Purpose | Entry | Exit |
|---|---|---|---|---|
| SCR-01 | Desktop viewer overlay | Represent initial, waiting, eligible (two icons), no-roster and hidden states inside the Twitch player. | A viewer watches or reloads the channel, restores extension visibility or returns from a team panel or status. | Hover a team icon, highlight the native extension menu, or leave the viewer surface. |
| SCR-02 | Desktop first-team panel | Present the first FACEIT team and its five players while the pointer is within its icon or panel. | Hover the left team icon of a confirmed current match. | Pointer leaves both, match or link changes, or Twitch hides the overlay. |
| SCR-03 | Desktop second-team panel | Present the second FACEIT team and its five players while the pointer is within its icon or panel. | Hover the right team icon of a confirmed current match. | Pointer leaves both, match or link changes, or Twitch hides the overlay. |
| SCR-04 | Mobile roster view | Show two team selectors for an eligible roster, or the appropriate empty/status state inside the opened Twitch mobile extension. | Open the mobile extension, return from a selected list or restore the view after a match update. | Tap a team selector, close the extension or encounter an authorization/failure state. |
| SCR-05 | Mobile selected team list | Reveal exactly the selected team's five players while retaining the team choices. | Tap either eligible team selector. | Tap the selected team again, dismiss the list, switch teams, close the extension, or invalidate the roster. |
| SCR-06 | Compact unavailability status | Explain temporary roster unavailability separately from ordinary absence; during the grace interval an otherwise eligible roster remains accessible. | Desktop native extension-menu highlight, or an opened mobile roster view during temporary failure. | End desktop native highlight, close the mobile extension, or restore eligible data. |
| SCR-07 | Existing broadcaster configuration | Reuse established channel-link replacement and unlinking; the confirmed outcome drives roster selection. | Authorized broadcaster opens configuration. | Save confirmed replacement or unlink, cancel, or leave with the current effective association. |
| SCR-08 | Denied roster access | Reject unauthorized roster requests or mutations without exposing another channel's state. | Viewer attempts an action outside the authenticated channel or obtains no valid channel context. | Continue with the authorized channel state if available, or leave the protected action. |

## Flows

### Flow: US-01 — Discover my current match

```mermaid
flowchart TD
    A["SCR-01 or SCR-04 Viewer opens stream or mobile extension"]
    B["SCR-01 or SCR-04 No eligible roster while broadcaster prepares"]
    C{"Known candidate verification result"}
    D["SCR-01 or SCR-04 Still preparing, no failure status"]
    E{"Observation window or retry budget remains?"}
    F["SCR-01 or SCR-04 Required information unavailable or incomplete"]
    G["SCR-06 Temporary unavailability when status is accessed"]
    H["SCR-01 or SCR-04 No eligible roster after terminal outcome or ordinary pre-game timeout"]
    I["SCR-01 or SCR-04 Both team choices become available with lists closed"]
    A --> B --> C
    C -->|Preparing| D --> E
    C -->|Unavailable or incomplete| F --> E
    E -->|Yes, verify again| C
    E -->|No, ordinary preparation| H
    E -->|No, failed verification| G
    C -->|Terminal outcome| H
    C -->|Gameplay confirmed and eligible roster| I
    G -->|Later relevant notification| B
```

A broadcaster with an existing channel link begins a new match. On either viewer surface, the roster remains unavailable during preparations. The extension rechecks a discovered match within its observation and retry budget. A temporary or incomplete verification remains hidden from roster inspection and exposes failure status if the budget is exhausted. Ordinary preparations have no failure status, and a terminal candidate never becomes visible. Once gameplay and the full eligible roster are confirmed, desktop icons or mobile team selectors become available automatically with their lists closed. A later relevant notification may resume verification after exhaustion. No broadcaster match entry is required.

### Flow: US-02 — See both match teams

```mermaid
flowchart TD
    A{"Viewer surface with eligible roster"}
    B["SCR-01 Two desktop team icons, lists closed"]
    C{"Which icon is hovered?"}
    D["SCR-02 First FACEIT team and five players"]
    E["SCR-03 Second FACEIT team and five players"]
    F["SCR-04 Open mobile extension, two selectors, lists closed"]
    G{"Which team is tapped?"}
    H["SCR-05 First FACEIT team and five players"]
    I["SCR-05 Second FACEIT team and five players"]
    A -->|Desktop| B --> C
    C -->|Left| D
    C -->|Right| E
    D -->|Pointer leaves icon and panel| B
    E -->|Pointer leaves icon and panel| B
    A -->|Mobile| F --> G
    G -->|First| H
    G -->|Second| I
    H -->|Tap second| I
    I -->|Tap first| H
    H -->|Tap selected team again or dismiss| F
    I -->|Tap selected team again or dismiss| F
```

The desktop viewer sees two icons and no open list until hovering one. The corresponding side panel reveals five nicknames and the linked player is highlighted when present. The mobile viewer opens the Twitch extension and sees two team selectors, then taps one to reveal its five nicknames. The other selector switches teams and retapping or dismissing the selected team closes the list. Both surfaces preserve the first and second FACEIT teams in source order throughout gameplay, even when game sides change.

### Flow: US-03 — Join while gameplay continues

```mermaid
flowchart TD
    A{"Viewer enters the channel"}
    B["SCR-01 Desktop channel opens, reloads or restores overlay"]
    C["SCR-04 Viewer opens or reopens the mobile extension"]
    D{"Authorized channel and eligible current roster known?"}
    E["SCR-08 Invalid channel context, protected state denied"]
    F["SCR-01 or SCR-04 No eligible roster, follow current status"]
    G{"Viewer surface"}
    H["SCR-01 Both icons available, both panels closed"]
    I["SCR-04 Both selectors available, no list expanded"]
    J["SCR-02 or SCR-03 Reveal hovered desktop team"]
    K["SCR-05 Reveal tapped mobile team"]
    A -->|Desktop| B --> D
    A -->|Mobile| C --> D
    D -->|Unauthorized| E
    D -->|No eligible roster| F
    D -->|Known and eligible| G
    G -->|Desktop| H -->|Hover| J
    G -->|Mobile| I -->|Tap| K
```

A viewer joining mid-game, reloading or returning to an opened extension gets the known eligible roster for the currently authorized channel. Desktop icons and mobile selectors start with lists closed. Hover or tap immediately reveals the chosen team without waiting for a new match notification. A denied channel context exposes no protected roster. An unresolved, empty or temporary-failure state follows US-07. Previously unknown match recovery remains outside this flow.

### Flow: US-04 — Control my overlay visibility

```mermaid
flowchart TD
    A["SCR-01 or SCR-04 Two viewers of the same current match"]
    B{"First viewer surface"}
    C["SCR-01 Desktop choices visible"]
    D["SCR-02 or SCR-03 Corresponding team panel opens"]
    E{"Pointer over icon or panel?"}
    F["SCR-02 or SCR-03 Keep current panel open"]
    G["SCR-01 Panel closes"]
    H["SCR-04 Mobile selectors, lists closed"]
    I["SCR-05 Selected team list"]
    J{"Mobile viewer action"}
    K["SCR-05 Other team list replaces selected list"]
    L["SCR-04 Return to selector after dismissal"]
    M["SCR-01 or SCR-04 Second viewer retains their selection"]
    N["SCR-01 or SCR-04 Close extension, later reopen with lists closed"]
    A --> B
    A --> M
    B -->|Desktop| C -->|Hover either| D --> E
    E -->|Yes| F --> E
    E -->|No| G --> C
    D -->|Twitch hides overlay| N
    B -->|Mobile| H -->|Tap either| I --> J
    J -->|Tap other| K --> J
    J -->|Retap selected or dismiss| L --> H
    J -->|Close extension| N
```

Two viewers watch the same match. One desktop viewer may enter the icon, move into the open panel and leave both to close it; moving inside the panel keeps it open. A mobile viewer may open, switch and dismiss a team selection by tap. Twitch hiding the desktop overlay or closing the mobile extension ends that local interaction; reopening starts without an expanded list and reads the current eligible state. All such actions affect only that viewer, while the second viewer's selection is unchanged.

### Flow: US-05 — Clear a finished roster

```mermaid
flowchart TD
    A["SCR-01 / SCR-04 or SCR-02 / SCR-03 / SCR-05 Active roster, list open or closed"]
    B{"Lifecycle change"}
    C["SCR-01 or SCR-04 Hide team choices and clear any open list"]
    D["SCR-01 or SCR-04 New viewers receive no ended roster"]
    E["SCR-01 or SCR-04 Replace roster and close previous list"]
    F["SCR-01 or SCR-04 New desktop icons or mobile selectors available"]
    G["SCR-01 / SCR-04 or SCR-02 / SCR-03 / SCR-05 Preserve current eligible roster and selection"]
    A --> B
    B -->|Valid terminal result for current match| C --> D
    B -->|Newer eligible confirmed match| E --> F
    B -->|Late duplicate or older match result| G
    B -->|Newer start not established| G
    B -->|Terminal event for older match| G
```

When a valid terminal notification or confirmed terminal outcome concerns the currently selected match, clear both surfaces even if subsequent detail retrieval fails. Open team lists close and new viewers cannot inspect the ended roster. A newer confirmed eligible match replaces the previously selected one and both surfaces reset their local selection. Delayed or duplicate notifications for a cleared or superseded match cannot restore its roster, and an older terminal event cannot clear the newer match. If reliable later gameplay start cannot be established, the existing eligible match remains selected.

### Flow: US-06 — Follow my channel link

```mermaid
flowchart TD
    A["SCR-07 Existing broadcaster configuration"]
    B["SCR-01 / SCR-04 or SCR-02 / SCR-03 / SCR-05 Viewers use current linked profile roster"]
    C{"Confirmed configuration outcome"}
    D["SCR-07 Cancel or confirmed failure retains actual association"]
    K["SCR-07 Reconcile unknown configuration response"]
    E["SCR-01 or SCR-04 Clear previous provider roster and open lists"]
    F{"Effective channel link after change"}
    G["SCR-01 or SCR-04 Unconfigured, no roster controls"]
    H["SCR-01 or SCR-04 New profile known eligible match, choices closed"]
    I["SCR-01 or SCR-04 New profile has no eligible match yet"]
    J["SCR-01 or SCR-04 Other channels retain their own links and roster selection"]
    A --> C
    B --> C
    C -->|Cancel or confirmed failure| D --> B
    C -->|Unknown response| K --> C
    C -->|Confirmed replacement or unlink| E --> F
    F -->|Removed| G
    F -->|Replacement with eligible match| H
    F -->|Replacement without eligible match| I
    E --> J
    E -->|Later notification for previous profile| F
```

The broadcaster uses the existing configuration journey. Cancellation or confirmed failure leaves the effective association intact. The existing configuration flow reconciles an unknown response; the roster follows the actual confirmed association even if the configuration response was lost. After a confirmed unlink, the desktop overlay and opened mobile extension clear the previous profile's roster. A confirmed replacement shows the new profile's known eligible match with its lists closed, or waits for confirmed eligibility. Later notifications for the old profile cannot restore its roster. Other channels retain their own link and match selection.

### Flow: US-07 — Trust my viewing context

```mermaid
flowchart TD
    A["SCR-01 or SCR-04 Viewer opens current channel experience"]
    B{"Authorized channel and permitted action?"}
    C["SCR-08 Deny access or mutation, expose no other channel state"]
    D{"Relevant confirmed roster state"}
    E["SCR-01 or SCR-04 No eligible roster, no team choices"]
    F["SCR-01 or SCR-04 Eligible team choices, inspect via US-02"]
    G["SCR-01 / SCR-04 or SCR-02 / SCR-03 / SCR-05 Last eligible roster remains available during grace interval"]
    H["SCR-06 Compact status while no roster is eligible"]
    O["SCR-01 or SCR-04 Temporarily unavailable with no team choices"]
    N["SCR-06 Compact status while previous roster remains eligible"]
    I{"Valid confirmation before original deadline?"}
    J["SCR-01 or SCR-04 Hide all roster choices and clear open lists"]
    K["SCR-01 or SCR-04 Restore eligible choices, lists closed if roster was invalidated"]
    L["SCR-01 / SCR-04 or SCR-02 / SCR-03 / SCR-05 Preserve verified channel state"]
    M["SCR-01 or SCR-04 Other linked participants see same match order and own highlight"]
    A --> B
    B -->|Cross-channel or unauthorized mutation| C
    B -->|Authorized viewer read| D
    D -->|Unconfigured, preparing, no match| E
    D -->|Complete eligible roster| F --> M
    D -->|Invalid roster or contradictory new details| J --> E
    D -->|Malformed or unauthenticated notification| L
    D -->|Temporary failure without eligible roster| O -->|Access status| H
    D -->|Temporary failure with eligible roster| G
    H -->|Dismiss or native highlight ends| O
    H -->|Later eligible confirmation| K
    G -->|Access status| N
    G --> I
    N -->|Dismiss status or state changes| I
    I -->|Successful confirmation of same eligible roster| L
    K --> F
    I -->|Repeated failure within original interval| G
    I -->|Sixty seconds elapsed| J
    I -->|Terminal or contradiction| J
    I -->|Confirmed replacement or newer eligible match| K
    I -->|Link removed or replacement without eligible match| J
    J -->|Later eligible confirmation| K
```

An authorized viewer can inspect only the relevant channel's current eligible roster. Cross-channel requests and unauthorized mutations are denied. Untrusted or malformed notifications leave verified state intact; an incomplete or contradicting successful roster response hides the affected roster until eligibility is restored. An ordinary no-match or pre-game state has no roster choices. If required FACEIT information is temporarily unavailable, the viewer can access compact status through Twitch's native extension-menu highlight on desktop or the opened mobile view. With an otherwise eligible prior match, roster access continues for at most 60 seconds from the first failure, without extending the deadline on repeated failures. Recovery restores eligible choices, while expiry or earlier invalidation hides choices and closes any open list. Independently configured channels receive only their linked participant's applicable match, with consistent FACEIT team order and the correct per-channel highlight.

## AC coverage

| AC | Shown by | Notes |
|---|---|---|
| AC-01 | US-01 → C to I (SCR-01, SCR-04) | Automatic availability after gameplay and complete roster, no broadcaster match entry. |
| AC-01b | US-01 → D or F to E, retry C, exhaustion G/H | Known candidate retry, ordinary preparation, terminal and failed verification branches. |
| AC-02 | US-01 → B, C to D/E | The pre-game state never exposes roster choices. |
| AC-03 | US-02 → B/C (SCR-01) | Desktop icons with both panels initially closed. |
| AC-03b | US-02 → C to D/E (SCR-02, SCR-03) | Left first team, right second team, correct names and profile highlight. |
| AC-03c | US-02 → F/G to H/I (SCR-04, SCR-05) | Mobile tap to expose five-player list, source order, switch or close. |
| AC-04 | US-03 → B/C to D/G to H/I to J/K | Known mid-game state is available on either surface without waiting for events. |
| AC-05 | US-04 → C to D/E/F/G; A to M | Desktop hover, movement within the panel and exit, independent viewers. |
| AC-05b | US-04 → H to I/J/K/L/N; A to M | Mobile selection, retap, dismissal, switching and reopen reset are viewer-local. |
| AC-06 | US-05 → B to C/D | Valid terminal outcome clears all current roster choices and open lists, including for later entrants. |
| AC-07 | US-05 → B to G | Duplicate or older event cannot restore a cleared roster or remove the newer match. |
| AC-07b | US-05 → B to E/F or G | Newer confirmed eligible match replaces prior one, later start is the precedence rule. |
| AC-08 | US-06 → C to E/F to G/H/I/J | Confirmed link change clears old data, respects independently configured channels and ignores old-profile notifications. |
| AC-09 | US-07 → B to C; US-03 → D to E (SCR-08) | Cross-channel and unauthorized action denial, protected state remains unexposed. |
| AC-10 | US-07 → D to L | Reject untrusted notifications; operational logging is backend-only, verified viewer state remains intact. |
| AC-11 | US-07 → D to J/E, then K only after confirmation | Hide incomplete or contradictory roster, never reveal partial players. |
| AC-12 | US-07 → D to E or O/H, J/E (SCR-06) | Ordinary no-match is distinct from temporary failure; native desktop highlight and opened mobile status. |
| AC-12b | US-07 → D to G/N/I, then L, K or J | Last eligible roster remains for up to 60 seconds from first failure, no extension on retry; earlier invalidation wins. |
| AC-13 | US-07 → F to M; US-06 → E to J | Match state is scoped to currently linked participants; FACEIT team order and per-channel highlight. |

## Assumptions ledger (Easy depth)

- US-01 — owner-approved automatic discovery is reflected on both viewer surfaces, including quiet preparations, bounded retry and failure status.
- US-02 — desktop hover reveals the corresponding team. Owner explicitly selected mobile two-selector interaction, with one mobile list at a time and tap/dismissal to close.
- US-03 — joining, reloading or reopening uses the known current roster and defaults to closed team lists on both platforms.
- US-04 — pointer and tap interactions remain local to each Viewer. Restoring after Twitch hides the overlay resets the expanded list and re-evaluates current eligibility.
- US-05 — any current match terminal outcome, newer match or stale event follows the clarified lifecycle decisions and clears or preserves both surfaces accordingly.
- US-06 — the existing saved association is authoritative. Unknown configuration responses are handled by the existing configuration reconciliation journey.
- US-07 — channel-scoped authorization, contradictory roster rejection, provider failure status and the 60-second grace interval govern both surfaces. The desktop status uses the documented native extension-menu highlight, while the mobile status appears in the opened extension view (hosted interaction remains to be verified).
- The owner selected responsive-both, and the current size remains M because both views share the same match state and role model. The additional mobile viewer surface is an input to architecture, screen design and testing.
- All seven user stories touch the UI. Notification authentication, lifecycle validation, retry policy, data storage, operational logging and delivery are design/implementation subjects, represented only by their observable outcomes in the diagrams. There are no backend-only user stories omitted.
