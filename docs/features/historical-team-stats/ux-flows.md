---
status: approved
feature_size: "S"
updated_at: "2026-12-26"
---

# UX flows — historical-team-stats

[Specification](./spec.md) · [Roster flows](../match-roster-overlay/ux-flows.md)

## Platform decisions

- **Responsive-both.** The owner confirmed desktop and mobile. In the absence of a project design system, these flows use the existing Twitch viewer surfaces and their screen identifiers.
- Hover opens a team on desktop. A tap selects a team on mobile. Both reveal all five cards in roster order without a second player interaction.
- Each viewer controls their own selection. A match or profile change clears it. The current match start is the common reference time.

## Screen inventory

| ID | Screen | Purpose | Entry | Exit |
|---|---|---|---|---|
| SCR-01 | Desktop viewer overlay | Offer both team icons for an eligible match | Watch the stream or leave a panel | Hover a team icon or lose access |
| SCR-02 | Desktop first-team panel | Compare the first team's players | Hover the first icon | Leave the icon and panel, change team or lose eligibility |
| SCR-03 | Desktop second-team panel | Compare the second team's players | Hover the second icon | Leave the icon and panel, change team or lose eligibility |
| SCR-04 | Mobile roster view | Offer team choices or wait for an eligible match | Open the extension or return from a list | Select a team, close the extension or lose access |
| SCR-05 | Mobile selected team | Inspect five cards in a scrolling list | Tap either team | Switch teams, dismiss the list or lose eligibility |
| SCR-08 | Denied roster access | Hide protected channel data | Access expires or the viewer changes channels | Establish authorized channel context |

## Flows

### Flow: US-01 — Compare recent player performance

```mermaid
flowchart TD
A["SCR-01 Two eligible teams"] -->|Hover first| B["SCR-02 Five names"]
A -->|Hover second| C["SCR-03 Five names"]
B --> D["SCR-02 First team cards"]
C --> E["SCR-03 Second team cards"]
F["SCR-05 Mobile team cards"] --> G["SCR-05 Read statistics"]
D --> H{"SCR-02 or SCR-03 or SCR-05 History state"}
E --> H
G --> H
H -->|Pending| I["SCR-02 or SCR-03 or SCR-05 Show loading on pending cards"]
I --> H
H -->|Complete or confirmed short| J["SCR-02 or SCR-03 or SCR-05 Show available summaries"]
H -->|Incomplete or failed| K["SCR-02 or SCR-03 or SCR-05 Keep names and verified fields"]
J --> L["SCR-02 or SCR-03 or SCR-05 Read map counts and ratings"]
K --> L
```

Hovering either team icon reveals all five names. Mobile viewers see the same information after selecting a team. Pending cards show a loading indicator. The summary uses the last 30 distinct completed CS2 matches or all matches in a confirmed shorter history. Matches counts lifetime CS2 and CS:GO games. The last five outcomes run oldest to newest as W, L, D or —. Each aggregate shows its contributing count. A failed retrieval preserves verified fields and marks unknowns with —. The full map pool uses the inclusive 30 days ending at match start. A confirmed unplayed map shows 0 and —. An unknown count shows —.

### Flow: US-02 — Identify the linked player

```mermaid
flowchart TD
A["SCR-02 or SCR-03 or SCR-05 Selected team"] --> B{"SCR-02 or SCR-03 or SCR-05 Linked identity present"}
B -->|Yes| C["SCR-02 or SCR-03 or SCR-05 Highlight only the linked player"]
B -->|No or nickname match only| D["SCR-02 or SCR-03 or SCR-05 Show all cards without a highlight"]
```

The viewer can identify the broadcaster by the linked-player marker, including while statistics load. The other team has no marker. A matching nickname alone never triggers one.

### Flow: US-03 — Inspect teams on mobile

```mermaid
flowchart TD
A["SCR-04 Team choices"] -->|Tap a team| B["SCR-05 Five cards in roster order"]
B -->|Scroll| C["SCR-05 Inspect the last card"]
C -->|Switch teams| D["SCR-05 Other team in roster order"]
B -->|Switch teams| D
D -->|Late results for former selection| E["SCR-05 Keep the selected team"]
B -->|Dismiss| A
C -->|Dismiss| A
D -->|Dismiss| A
E -->|Dismiss| A
```

The viewer taps either team and can scroll to the fifth card. Switching replaces the list even when the former team is still loading. Late results cannot change the visible selection. Dismissal returns to the two team choices.

### Flow: US-04 — Control my own panel

```mermaid
flowchart TD
A["SCR-01 Desktop overlay"] -->|Hover| B["SCR-02 or SCR-03 Team panel"]
B -->|Move into panel| B
B -->|Leave icon and panel| A
C["SCR-04 Mobile choices"] -->|Select| D["SCR-05 Team panel"]
D -->|Dismiss| C
B --> E["SCR-02 or SCR-03 Other viewer keeps their selection"]
D --> F["SCR-05 Other viewer keeps their selection"]
B -->|Access expires or channel changes| G["SCR-08 Clear the selection immediately"]
D -->|Access expires or channel changes| G
G -->|Late data| G
G -->|Authorized desktop context| A
G -->|Authorized mobile context| C
```

Moving into the desktop panel keeps it open. Leaving both the panel and icon closes it. Mobile viewers dismiss their own list. Neither action changes another viewer's selection, the shared roster or the linked profile. An expired grant or a channel change immediately closes the panel and discards late data. A valid channel starts with no selected team.

### Flow: US-05 — Follow the current match

```mermaid
flowchart TD
A["SCR-02 or SCR-03 or SCR-05 Open team"] --> B{"SCR-02 or SCR-03 or SCR-05 Confirmed change"}
B -->|Same match and new roster| C["SCR-02 or SCR-03 or SCR-05 Replace departing player in place"]
C -->|Late results for departing player| D["SCR-02 or SCR-03 or SCR-05 Keep the new roster"]
B -->|Match ends or changes or profile changes| E["SCR-01 or SCR-04 Close and clear selection"]
E -->|Late data from previous context| E
E -->|Eligible match| F["SCR-01 or SCR-04 Offer both teams"]
F -->|New viewer selection| A
```

The broadcaster's linked profile determines the current match. A confirmed substitution updates the open roster in place and discards the departing player's pending results. The replacement uses the original match start. A match ending, a new match or a profile change clears the panel. Late data cannot restore it. Once a roster is eligible, the viewer selects a team again.

## AC coverage

| AC | Shown by | Notes |
|---|---|---|
| AC-01 | US-01 B–E, H–L | Five cards, loading and available values |
| AC-02 | US-01 J, US-05 C | Distinct matches and fixed reference time |
| AC-03 | US-02 B–D | Identity match or no highlight |
| AC-04 | US-03 A–D | Select, scroll and switch |
| AC-05 | US-04 B–F | Independent desktop and mobile selections |
| AC-06 | US-05 E–F | Clear selection and require a new choice |
| AC-06b | US-05 C–D | Replace a player and reject late results |
| AC-07 | US-01 J–K | Confirmed short history or interrupted retrieval |
| AC-08 | US-01 H–L | Keep names and distinguish missing values from zero |
| AC-09 | US-03 D–E, US-04 A–D | Preserve an active selection and honor dismissal |
| AC-10 | US-04 G | Invalidate access and discard late data |
| AC-11 | US-01 L | Full map pool over 30 days independently of the 30-match summary |
