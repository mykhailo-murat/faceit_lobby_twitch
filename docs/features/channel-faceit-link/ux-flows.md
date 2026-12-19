---
status: approved
feature_size: "M"
updated_at: "2026-12-19"
---

# UX flows — channel-faceit-link

> Source: [approved specification](./spec.md) and [project glossary](../../../CONTEXT.md).
> The diagrams describe navigation and observable outcomes for the configuration feature. They inform design, sequences, screens and UI acceptance tests.

## Platform decisions

- **Posture:** desktop-first — the Twitch broadcaster's web-based extension configuration surface, confirmed by the project owner. `docs/design-system.md` is pending.
- Configuration uses a single settings view with an inline profile preview. Unlinking requires a separate confirmation within that view.
- Configuration authority comes from the current Twitch channel owner. The existing viewer surface remains the entry context for the authorization scenario.
- The general test-phase match enrollment prerequisite appears for every saved profile. A dedicated enrollment status is a later feature.
- Provider errors and unknown operation outcomes provide a recovery path within configuration.

## Screen inventory

| ID | Screen | Purpose | Entry | Exit |
|---|---|---|---|---|
| SCR-01 | Channel configuration | Display the saved or unconfigured channel state, allow profile lookup, change or unlink, and communicate loading, error and reconciliation states. | The authorized broadcaster opens the Twitch extension configuration or returns from a preview or confirmation. | Inline profile preview, unlink confirmation, or the channel configuration state after an action. |
| SCR-02 | Profile preview | Present the resolved profile, canonical nickname, public profile link and CS2 eligibility for review before confirmation. | A profile lookup returns a resolved profile. | Confirm an eligible profile, change the search, cancel, or return to channel configuration. |
| SCR-03 | Unlink confirmation | Show the currently selected linked profile and ask for confirmation of its removal. | An authorized broadcaster initiates unlinking from a saved configuration. | Saved link removed, cancellation, failure, or return with the latest profile if the association changed. |
| SCR-04 | Configuration access denied | Explain that configuration requires authority for the target channel and keep its private state protected. | The actor lacks the required channel-owner authority. | Close or leave the protected configuration. |
| SCR-05 | Viewer entry | Existing Twitch viewer surface, included as context for testing configuration authorization. | The viewer opens the extension on a channel. | Remain in the viewer experience or encounter access denial on an attempt to use protected configuration. |

## Flows

### Flow: US-01 — Find a FACEIT profile

```mermaid
flowchart TD
    A["SCR-01 Authorized channel configuration"]
    B["SCR-01 Enter nickname and search"]
    C{"Trimmed nickname nonempty?"}
    D["SCR-01 Explain empty input"]
    E["SCR-01 Exact FACEIT lookup"]
    F{"Lookup result"}
    G["SCR-01 Explain rejected nickname or missing profile"]
    H["SCR-01 Explain timeout, temporary failure or lookup restriction"]
    I["SCR-02 Show canonical nickname, public profile link and CS2 eligibility"]
    J{"CS2 eligible?"}
    K["SCR-02 Explain CS2 account requirement"]
    L["SCR-02 Eligible profile ready for confirmation"]
    A --> B --> C
    C -->|No| D --> B
    C -->|Yes| E --> F
    F -->|Invalid or missing| G --> B
    F -->|Temporary or restricted| H --> B
    F -->|Resolved| I --> J
    J -->|No| K --> B
    J -->|Yes| L
```

An authorized broadcaster enters a nickname, with leading and trailing whitespace removed before exact lookup. Empty input, a rejected nickname and a confirmed missing profile produce correction guidance. A temporary provider failure, timeout or lookup restriction produces a distinct retry message. A resolved profile is shown with its canonical nickname, public profile link and CS2 eligibility. An ineligible profile cannot be confirmed. The lookup and all of its failure branches leave the saved link intact.

### Flow: US-02 — Confirm a channel link

```mermaid
flowchart TD
    A["SCR-02 Current eligible profile preview"]
    B{"Broadcaster action"}
    C["SCR-01 Invalidate preview and retain saved link"]
    D["SCR-01 Run new successful lookup"]
    E{"Current eligible selection?"}
    F["SCR-01 Explain need for a new confirmed selection"]
    G["SCR-02 Revalidate selected Player ID and CS2 eligibility"]
    H{"Verification result"}
    I["SCR-02 Explain failure, correct or retry"]
    J["SCR-02 Save confirmed association"]
    K{"Save result known?"}
    L["SCR-01 Explain failed save and retain association"]
    M["SCR-01 Show saved link and general enrollment prerequisite"]
    N["SCR-01 Show unknown result and reload actual state"]
    A --> B
    B -->|Edit, new search, cancel or proof expiry| C
    C -->|Search again| D --> A
    B -->|Confirm| E
    E -->|No| F --> D
    E -->|Yes| G --> H
    H -->|Failure| I
    I -->|Correct| D
    I -->|Retry current selection| G
    H -->|Verified| J --> K
    K -->|Confirmed success| M
    K -->|Confirmed failure| L
    L -->|Retry valid selection| G
    K -->|Unknown| N
```

The eligible preview remains confirmable until the broadcaster edits the nickname, starts another lookup, cancels or the proof expires. Those events invalidate the selection in the UI and require a new successful lookup. The proof expires after ten minutes. On every confirmation the server verifies the proof and revalidates the selected Player ID and CS2 eligibility before saving. A verification or confirmed save failure preserves the saved association and provides a correction or retry path. A repeated confirmation of the same Player ID refreshes display information and keeps exactly one association. On successful save the broadcaster sees the selected profile and the general match-event enrollment prerequisite. An unknown outcome enters the actual-state reconciliation flow in US-03.

### Flow: US-03 — View my saved configuration

```mermaid
flowchart TD
    A["SCR-01 Open or reopen configuration"]
    B["SCR-01 Load current link state"]
    C{"Load result"}
    D["SCR-01 Show loading error and retry"]
    E["SCR-01 Display saved profile and general enrollment prerequisite"]
    F["SCR-01 Display unconfigured channel"]
    G["SCR-01 Unknown result of confirmed change"]
    H["SCR-01 Reload actual link state"]
    I{"Reconciliation result"}
    J["SCR-01 Retain unknown-result indication and retry state check"]
    K["SCR-01 Display actual state at read, retain unknown prior operation result and allow recheck"]
    A --> B --> C
    C -->|Load failed| D --> B
    C -->|Saved link| E
    C -->|Confirmed absent| F
    G --> H --> I
    I -->|Saved link found or confirmed absent| K
    K -->|Retry state check| H
    I -->|Reload failed| J --> H
```

Opening configuration, including after a service restart, loads the actual saved state. A successfully loaded link displays the confirmed profile and testing prerequisite; a confirmed absence displays the unconfigured state. Loading errors provide a retry and keep the state unresolved until it can be checked. A renamed FACEIT profile remains linked by the same Player ID, and its displayed nickname changes only after successful reconfirmation. If a confirmed create, replace or unlink loses its response, the broadcaster sees the unknown-result state while the actual link is checked. A failed recheck retains that indication and permits another state check. A successful check displays the saved or unconfigured state as of the read. The earlier operation may still be processing, so the unknown-operation indication and the option to recheck remain available.

### Flow: US-04 — Replace a linked profile

```mermaid
flowchart TD
    A["SCR-01 Existing saved profile"]
    B["SCR-01 Start change and search by nickname"]
    C{"Lookup and eligibility result"}
    D["SCR-01 Correct input or retry lookup"]
    E["SCR-02 Preview ineligible profile and explain CS2 requirement"]
    F["SCR-02 Preview eligible replacement"]
    G{"Broadcaster action"}
    H["SCR-01 Keep current association"]
    I["SCR-02 Revalidate and confirm selected Player ID"]
    J{"Outcome"}
    K["SCR-02 Explain verification or confirmed save failure"]
    L["SCR-01 Show new saved association"]
    M["SCR-01 Reload actual state after unknown result"]
    N["SCR-01 Other authorized session records a successful save"]
    O["SCR-01 Reopen and show last recorded successful association"]
    A --> B --> C
    C -->|Invalid, missing or temporary failure| D --> B
    C -->|Ineligible| E --> B
    C -->|Eligible| F --> G
    G -->|Cancel| H
    G -->|Edit or search again| B
    G -->|Confirm| I --> J
    J -->|Confirmed failure| K
    K -->|Correct| B
    K -->|Retry valid selection| I
    J -->|Success| L
    J -->|Unknown| M
    L -->|Concurrent successful change| N --> O
```

The broadcaster starts the change with their previous link still effective. Lookup and confirmation reuse the profile validation rules. Cancellation or a confirmed failure leaves the association intact as far as this operation is concerned; independent successful changes remain effective. A successful replacement switches the channel to the newly selected Player ID. If another authorized session successfully saves a different selection, reopening configuration shows the association recorded last and one effective link remains. An unknown save outcome returns to US-03 for reconciliation.

### Flow: US-05 — Unlink a FACEIT profile

```mermaid
flowchart TD
    A["SCR-01 Existing saved profile"]
    B["SCR-03 Show specific linked profile for removal"]
    C{"Broadcaster action"}
    D["SCR-01 Preserve saved association"]
    E{"Confirmed profile still current?"}
    F["SCR-01 Show current profile and request new confirmation"]
    G["SCR-03 Apply confirmed unlink"]
    H{"Outcome"}
    I["SCR-01 Show unconfigured state"]
    J["SCR-01 Explain confirmed failure and offer retry"]
    K["SCR-01 Reload actual state after unknown result"]
    A -->|Unlink| B --> C
    C -->|Cancel| D
    C -->|Confirm| E
    E -->|Changed by another session| F
    F -->|Choose unlink again| B
    E -->|Same profile| G --> H
    H -->|Success| I
    H -->|Confirmed failure| J --> A
    H -->|Unknown| K
```

The broadcaster opens a confirmation for the specifically displayed profile. Cancellation preserves the association. Confirmation removes that profile only if it is still the current selection. When another session has replaced the profile, configuration displays the newer association and requires a fresh unlink confirmation. Success shows the persistent unconfigured state. A confirmed failure offers retry guidance and makes no change through the failed operation. An unknown result enters US-03 reconciliation.

### Flow: US-06 — Keep channel configuration isolated

```mermaid
flowchart TD
    A["Broadcaster opens configuration or invokes a configuration action"]
    B{"Verified owner of target channel?"}
    C["SCR-04 Deny protected configuration access or action"]
    D["SCR-01 Authorized channel configuration"]
    E["SCR-01 Apply own-channel configuration flow"]
    F["SCR-01 Another authorized channel independently links the same FACEIT profile"]
    G["SCR-01 First channel changes or unlinks its profile"]
    H["SCR-01 Other broadcaster reopens and sees their existing link"]
    A --> B
    B -->|No| C
    B -->|Yes| D --> E
    E -->|Shared profile across channels| F --> G --> H
```

A broadcaster can search, read or mutate only the private configuration for the verified channel they own. Attempts targeting another channel or lacking owner authority are denied without exposing its private configuration or changing either association. Two authorized channels can independently link the same FACEIT player. When one channel subsequently changes or unlinks, reopening the other channel shows its original association intact.

### Flow: US-07 — Maintain a trustworthy viewer context

```mermaid
flowchart TD
    A["SCR-05 Existing viewer entry"]
    B{"Viewer reaches protected configuration?"}
    C["SCR-05 Continue viewing"]
    D{"Verified channel-owner authority?"}
    E["SCR-04 Deny search, private read or mutation"]
    F["SCR-01 Authorized broadcaster configuration"]
    A --> B
    B -->|No| C
    B -->|Yes| D
    D -->|No| E
    D -->|Yes| F
```

A viewer normally remains in the existing viewer surface. If an actor attempts to use protected configuration, authority is checked for the target channel. A viewer or any actor without the verified owner role is denied profile lookup, private configuration read and all association mutations. The saved association remains unchanged. A verified channel owner follows the ordinary configuration entry flow in their owner context.

## AC coverage

| AC | Shown by | Notes |
|---|---|---|
| AC-01 | US-01 → trimmed nickname, exact lookup, resolved preview (SCR-02) | Canonical profile and eligibility are visible. |
| AC-02 | US-01 → empty input or invalid/missing lookup (SCR-01) | Distinct reason and correction. |
| AC-02b | US-01 → temporary or restricted lookup (SCR-01) | Retry guidance preserves link. |
| AC-03 | US-01 and US-04 → ineligible preview (SCR-02) | Confirmation is blocked until a fresh eligible selection. |
| AC-04 | US-02 → current selection, revalidation, successful save | Success is confirmed after the link is durably saved. |
| AC-04b | US-02 → verification failure | Correct or retry without changing association. |
| AC-05 | US-02 → saved configuration with general enrollment prerequisite | Enrollment status remains a deferred capability. |
| AC-06 | US-02 → selection is missing or invalid | Require eligible selection before confirmation. |
| AC-06b | US-02 → edit, new search, cancel or proof expiry; US-04 → edit/search | Invalidate the UI preview and preserve saved link. |
| AC-07 | US-02 → successful same-profile confirmation | Refresh confirmed display information, retain one link. |
| AC-08 | US-03 → saved link load, including restart | Display saved profile and testing prerequisite. |
| AC-09 | US-03 → saved link, US-02 → explicit reconfirmation | Same Player ID and last confirmed nickname until reconfirmed. |
| AC-10 | US-03 → loading failed (SCR-01) | Distinguish load failure and confirmed absence. |
| AC-10b | US-03 → unknown result, reload and retry state check | Display actual configuration at read and keep prior operation outcome unknown. |
| AC-11 | US-04 → successful replacement (SCR-01) | Effective association becomes the newly confirmed profile. |
| AC-12 | US-04 → invalid lookup, cancel or confirmed failure | Failed action preserves association and independent successful changes. |
| AC-13 | US-04 → other session successful save and reopen | One association, most recently recorded successful save shown. |
| AC-14 | US-05 → confirmed unlink success, SCR-01 unconfigured; US-03 → reopen | The unconfigured state persists. |
| AC-14b | US-05 → changed profile, return to current configuration | Fresh confirmation is required. |
| AC-15 | US-05 → cancel or confirmed failure | Preserve association and offer retry or a new confirmation. |
| AC-16 | US-06 → owner authority check and access denied | Include cross-channel private read and search, plus mutation attempts. |
| AC-17 | US-06 → two channels independently use same profile and one changes | Verify other channel's saved state by reopening. |
| AC-18 | US-07 → unauthorized search, private read or mutation | Viewer remains unable to alter channel link. |
