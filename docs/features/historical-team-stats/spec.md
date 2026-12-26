---
status: Draft
owner: "Project owner"
reviewers: ["Tech Lead", "Security Lead"]
updated_at: "2026-12-26"
feature_size: "S"
---

# Spec — historical-team-stats

> [Feature glossary](./CONTEXT.md) · [Project glossary](../../../CONTEXT.md) · [Product brief](../../idea-brief.md) · [Roster requirements](../match-roster-overlay/spec.md) · [FACEIT room player card](../../design-concepts/faceit-room-player-card.png) · [Approved concept](../../design-concepts/historical-team-stats.png) · [FACEIT evidence](../../faceit-verification.md)

## 1. Context

Viewers watching a CS2 stream on Twitch can see the current FACEIT teams but need to leave the stream to compare players' past performance.

The roster overlay is complete. Matchmaking checks confirmed that completed matches expose individual results while the ongoing match was absent from player history. This supports historical comparisons during play.

Opening a team reveals five player cards in roster order, with the linked player highlighted. Desktop viewers hover over the team icon and mobile viewers select a team. Each viewer controls their own panel.

Each card separates recent performance over the last 30 completed CS2 matches from map activity over the last 30 days. The requested display order and sample formatting are Matches (6 099), Wins (53 %), Rating (1,15), Swing (+0,86 %), K/D/A (17/16/5), K/D (1,07), K/R (0,76) and ADR (85,6). The sample illustrates formatting. The [owner's FACEIT match room screenshot](../../design-concepts/faceit-room-player-card.png) guides the visual layout of the player cards. The generated concept guides the placement of the team panel on Twitch. Both owner-provided card references show a profile header, a separate Matches counter and a Last 30 matches strip. Matches counts all CS2 and CS:GO matches on the FACEIT account, with a labeled CS2-only fallback when CS:GO is unverified. Only completed CS2 matches contribute to the recent summary. The recent summary uses up to 30 completed matches, including all available matches when fewer than 30 exist.

The owner revised the lifecycle during design. This feature supersedes the earlier roster-only visibility rules for the enriched viewer. Keep a frozen lineup after a match ends or is cancelled, until another match is confirmed for the same link.

## 2. Goals

- Make recent performance visible for the entire selected team in one interaction.
- Preserve roster visibility when historical information is incomplete.
- Keep every card associated with the correct player and last confirmed match.

## 3. Non-goals

- Live performance figures require a separately verified source.
- Manual match selection would bypass automatic roster discovery.
- Self-service event enrollment and match recovery are separate roadmap steps.

- Extra details on individual player hover are a future enhancement. Role scores are a possible extension.

## 4. User stories

### US-01: Compare recent player performance
**As a** Viewer
**I want** to see the last 30 completed CS2 matches summarized for each player and keep all five names visible if any history is missing
**So that** I can compare all five players while watching the stream.


### US-02: Identify the linked player
**As a** Viewer
**I want** to recognize the linked player in the team
**So that** I can find the broadcaster's statistics.

### US-03: Inspect teams on mobile
**As a** Viewer
**I want** to select a team and scroll through its cards
**So that** I can inspect every player on a small screen.

### US-04: Control my own panel
**As a** Viewer
**I want** to open and close a team independently
**So that** other viewers' choices do not interrupt my viewing.

### US-05: Follow the last confirmed match
**As a** Broadcaster
**I want** the cards to follow my linked profile's last confirmed match automatically
**So that** viewers can inspect the confirmed lineup until a new game starts.
## 5. Acceptance criteria

### AC-01 (US-01) — Desktop team comparison

Given a confirmed five-player team and complete history, when a viewer hovers over its team icon, the panel shows all five cards in roster order. Each card shows the avatar, country flag, nickname, Elo, skill level, linked-player indicator where applicable, five recent results, a map breakdown and a separate statistics strip. The Last 30 days section lists the full FACEIT CS2 matchmaking pool fixed at match start, using a common window from exactly 30 days before the current match start through that start, including both boundaries. Each entry shows its short name, the number of completed matches on that map and their average FACEIT Rating, for example DUS 16 1,66. A map with no matches shows 0 and —. The strip labels the Last 30 matches and displays Wins, Rating, Swing, K/D/A, K/D, K/R and ADR in that order. The combined account-wide CS2 and CS:GO match count appears beside the strip as Matches. If the CS:GO count cannot be verified, show the verified lifetime CS2 count as Matches (CS2). If neither the combined count nor the CS2 count is verified, show —. All values are visible without hovering over individual players. Both teams become selectable together only after all ten cards have reached a final outcome. Until then show a match-level loading status without team cards.

### AC-02 (US-01) — Historical window invariant

Given 31 distinct completed CS2 matches, a duplicate record and one ongoing match, the seven recent metrics use only the newest 30 completed matches. The ongoing match and the oldest completed match contribute nothing to those metrics. A duplicated match counts only once. All players share the current match start as the reference time. Reopening the panel, switching teams or a subsequent roster change does not advance the reference time or refresh completed statistics.

### AC-03 (US-02) — Linked player

When the selected team includes the linked player, only that card carries the linked-player highlight. A matching nickname alone does not qualify a player for this highlight.

### AC-04 (US-03) — Mobile selection

When the viewer selects a team on mobile, the same five cards appear in a vertical list. The viewer can scroll to the last card and switch teams without opening individual cards.

### AC-05 (US-04) — Independent viewing across sessions

When two viewers select different teams, closing one panel leaves the other viewer's selection intact.

### AC-06 (US-05) — Match changes

After a confirmed match ends or is cancelled, all authorized viewers, including new arrivals, can still open either team from the last published snapshot. A room announcement alone does not replace it. When FACEIT confirms a new ongoing match with a complete roster, close the old panel, clear the selection and discard late data. Show loading until both new teams are ready, then offer both for a fresh selection. A link change clears the previous profile immediately.

### AC-06b (US-05) — Frozen lineup

Freeze the original ten identities and team order at the first complete gameplay confirmation. Departures, returns and substitutions within that match leave the snapshot unchanged. Prepare history in advance when a candidate roster is known. Reconcile it with the confirmed lineup and match start before publishing. If collection fails permanently for a field, publish — for it alongside verified values.

### AC-07 (US-01) — Short history

Given a player with 12 completed matches, the recent summary uses all 12. The recent results show the newest five distinct completed CS2 matches from the same history, or all available results if fewer than five exist. Show these results left to right from oldest to newest. Use W for a win, L for a loss, D for a draw and — for an unknown outcome. Keep unknown outcomes in their original positions. A short history never removes a player from the roster. Use a shorter sample only when the history is confirmed complete. If retrieval stops after 12 of 30 matches, show only independently verified fields and mark unverified aggregates with —.

### AC-08 (US-01) — Missing history error

When one player has no history or a lookup fails, all five names remain visible. Other players retain their available figures. Keep unavailable fields visible as — and display measured zeros as zero. Missing records never expand the recent summary beyond the latest 30 matches. An unknown map count displays —, while a confirmed absence of matches displays 0. Give every contributing match equal weight. Average per-match K/D, K/R, ADR, K/D/A components, Rating and Swing. Wins is the share of wins among known outcomes. For a verified match window with missing individual values, calculate each aggregate from the matches with the required data and show its contributing match count. If none contribute, show —. For example, 16 matches on Dust II with 14 ratings produce a map count of 16 and an average based on 14 ratings.

### AC-09 (US-04) — Switching teams

Moving the pointer from a desktop team icon into its panel keeps the panel open. Leaving both closes it. On mobile the viewer can dismiss the panel or switch teams. If results arrive after a switch, the visible cards still belong to the selected team.

### AC-10 (US-05) — Viewer authorization

A viewer can inspect the current team's statistics only within the authorized channel. Selecting a team cannot change the broadcaster's linked profile or the shared match. On access expiry or channel change, immediately close the panel, clear its selection and discard late results from the previous access context.

### AC-11 (US-01) — Independent map window

Given 42 completed CS2 matches in the last 30 days and an older match, the map section counts all 42 recent matches on maps in the pool, including the 12 outside the summary. It excludes the older match, CS:GO and ongoing games. If 16 of those matches were on Dust II with a mean Rating of 1,66, the entry reads DUS 16 1,66. A pool map with no games remains visible with 0 and —. The summary still uses only the latest 30 completed CS2 matches.

## 6. Non-functional requirements

The project owner confirmed the following acceptance targets.

| Requirement | Target | Measurement |
|---|---|---|
| Panel response | p95 ≤ 500 ms | Time from hover or tap to visible five-card roster and from dismissal to closure with a published snapshot across 10 concurrent viewer sessions |
| Desktop width | 38–42% of video width | Compare panel and video widths in desktop acceptance screenshots |
| Match changes | p95 ≤ 10 s | Measure from confirmation of a new match to disappearance of old cards in open sessions. Clear on link or access change immediately. |

## 6.1 Security / privacy

Show only public player data for the authorized channel's last confirmed snapshot under its current link. Verify zero cross-channel disclosures during channel switches, expired access and delayed responses. Keep private account data and credentials outside the viewer surface.

## 7. Metrics / KPIs

- Team comparison — baseline 0 teams with integrated statistics. Before acceptance, 100% of complete-history desktop and mobile scenarios show all five cards after one team interaction.
- Accuracy — baseline 0 verified summaries. Before acceptance, 100% of required fields are populated for complete reference histories and all supported values match independently calculated references for full and short histories.
- Roster continuity — baseline 0 verified statistics failure scenarios. Before acceptance, 100% of missing-history scenarios preserve all five names and the correct highlight.

## 8. Open questions

[FACEIT data](https://docs.faceit.com/api/data/) describes match history and player results. [Rating](https://support.faceit.com/hc/en-us/articles/26530513602716-FACEIT-Rating-FAQ) and [Round Swing](https://support.faceit.com/hc/en-us/articles/27123235446428-FACEIT-Season-8-Understanding-Round-Swing) require verification against actual match records.

- [x] Which verified map IDs and short names constitute the current FACEIT CS2 matchmaking pool? Use a versioned list fixed at match start. — owner: Tech Lead, due: before implementation.
- [x] Verify the lifetime counts, map pool and availability of Rating and Swing. Wins, K/D/A, K/D, K/R and ADR are required for complete reference histories. Keep unsupported fields unavailable. — owner: Tech Lead, due: before implementation.

[Approved pool and provider evidence](verification.md#t1--provider-evidence-and-read-policies) define the versioned list and verified fields.
