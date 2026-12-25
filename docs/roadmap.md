---
status: living
updated_at: "2026-12-20"
---

# Roadmap — faceit-lobby-twitch

This roadmap decomposes the product into observable increments. Scope and timing estimates can change as the FACEIT evidence becomes available.

## Destination

A publicly installable Twitch extension lets a broadcaster link a FACEIT profile once so viewers can see both CS2 5×5 teams from game start in regular matchmaking, clubs, and tournaments and inspect player stats without leaving Twitch.

## Steps

| # | Step | Source | Size | Status |
|---|---|---|:---:|---|
| 1 | Establish the scaffold. The backend boots, both Twitch views build, and local checks and SQLite migrations run. [Scaffold tasks](features/_scaffold/) | [Architecture map § Stack](architecture-map.md#stack) | S | shipped |
| 2 | Verify baseline FACEIT matchmaking for pre-enrolled players. Real webhook events identify new matches before game start, match details return both rosters, and statistics become available after completion. [Verification increment](features/faceit-match-verification/) | [Idea brief § 7. Recommendation](idea-brief.md#7-recommendation) and [verification evidence](faceit-verification.md#first-verified-faceit-delivery) | M | shipped |
| 3 | Link a FACEIT profile once (`channel-faceit-link`). A broadcaster enters a nickname in the configuration view, the backend resolves its FACEIT player ID, and the channel association survives a restart. [Feature specification](features/channel-faceit-link/) | [Idea brief § 3. Users](idea-brief.md#3-users) and [development decision](faceit-verification.md#development-sequencing-decision) | M | shipped |
| 4 | Show both teams in the Twitch player (`match-roster-overlay`). Webhook events update the linked broadcaster's current match, viewers can reveal both five-player team lists via desktop edge icons or mobile team selectors from game start, and the roster clears at match end. Develop and test with pre-enrolled players. [Feature specification](features/match-roster-overlay/) | [Idea brief § 2. Problem](idea-brief.md#2-problem) and [verification evidence](faceit-verification.md#first-verified-faceit-delivery) | M | shipped |
| 5 | Inspect historical player stats directly in the opened team panel. All five player cards appear together on desktop hover or mobile team selection, with no extra per-player action. [Approved concept](design-concepts/historical-team-stats.png). | [Idea brief § 2. Problem](idea-brief.md#2-problem) and [§ 5. Out of scope](idea-brief.md#5-out-of-scope) | S | idea |
| 6 | Verify and complete coverage for regular matchmaking, clubs, and tournaments, including mid-match recovery, missed events, and consecutive matches. | [Idea brief § 8. Open questions](idea-brief.md#8-open-questions) and [remaining evidence](faceit-verification.md#evidence-still-required) | M | idea |
| 7 | Enable self-serve webhook enrollment for newly linked broadcasters → see [Not yet specified](#not-yet-specified). | [Idea brief § 3. Users](idea-brief.md#3-users) and [onboarding constraint](faceit-verification.md#self-serve-onboarding-constraint) | fog | idea |
| 8 | Verify and release the public Twitch extension. Exercise independent viewer interactions and delayed video in hosted desktop and mobile testing, submit for Twitch review, and make the approved extension publicly installable. | [Idea brief § 3. Users](idea-brief.md#3-users), [§ 6. Risks](idea-brief.md#6-risks), and [§ 8. Open questions](idea-brief.md#8-open-questions) | M | idea |
| 9 | Show current-match player stats → see [Not yet specified](#not-yet-specified). | [Idea brief § 5. Out of scope](idea-brief.md#5-out-of-scope) and [§ 8. Open questions](idea-brief.md#8-open-questions) | fog | idea |

**Link a FACEIT profile once** (`channel-faceit-link`) completed implementation, review and local ship verification. The next development increment is step 4, Show both teams in the Twitch player, using pre-enrolled test players. Hosted Twitch acceptance for channel configuration remains pending. Public release depends on self-serve enrollment and verification of coverage across all three match types.

## Not yet specified

| Area | What we'd have to learn | Blocks | How it gets sharpened |
|---|---|:---:|---|
| Self-serve webhook enrollment | A supported way to activate and remove match-event tracking for each broadcaster after they link a FACEIT profile. The static user list currently requires developer intervention. | 7, 8 | Continue the FACEIT developer support inquiry. Verify any approved subscription mechanism against a second broadcaster. Define the increment once the supported lifecycle and access constraints are known. |
| Current-match player stats | Which supported source can provide useful per-player figures during play, and at what freshness and coverage across the three match types. Observed Data API match stats became available after completion. | 9 | Compare responses with actual match progress during and after live games. If an in-game source is verified, define and size the increment and revisit release sequencing. |

## Out of scope

- Manual entry of a FACEIT match link. Streamers link a profile once and the extension identifies each match automatically.
- Coverage before game start. The agreed viewer experience begins at game start.

## Open decisions

| # | Question | Type | Owner | Blocks |
|---|---|:---:|:---:|:---:|
| D1 | Do club and tournament matches expose full rosters by game start, and can detection recover from mid-match startup, missed events, or consecutive matches? | prototype | agent | 6, 8 |
| D2 | Which supported FACEIT access enables self-serve match-event enrollment and removal for a newly linked broadcaster? | research | agent | 7, 8 |
| D3 | Which supported source exposes per-player figures during actual gameplay? | prototype | agent | 9 |
| D4 | Which approved-design candidate metrics are supported by FACEIT and what completed-match window, calculation and missing-data behavior should the first five-player team panel use? Desktop and mobile team-level direct display is approved. Reassess size after field/source verification. | grilling | human | 5, 8 |
| D5 | With two independent viewers and delayed video, what timing behavior keeps the roster aligned with the match each viewer is watching? | prototype | agent | 8 |

## Decisions so far

- Develop with manually pre-enrolled players. The verified matchmaking workflow unlocks channel linking and the roster overlay. [Development sequencing decision](faceit-verification.md#development-sequencing-decision)
- Use match lifecycle Webhooks for new matchmaking IDs and the Data API for rosters and completed-match statistics. [Webhook evidence](faceit-verification.md#first-verified-faceit-delivery)
- Complete club and tournament coverage and self-serve enrollment before the public release. [Development sequencing decision](faceit-verification.md#development-sequencing-decision)
- Ship rosters and historical player stats as the baseline experience. Live per-player figures remain a future increment. [Idea brief § 5. Out of scope](idea-brief.md#5-out-of-scope)
- Historical stats UX approved on 2026-12-20: open one team to immediately show all five players' compact statistic cards, without a second player-level interaction. Target approximately 40% desktop video width for the enriched stats panel and use a vertically scrolling mobile list. Candidate values shown in the approved concept are ELO, level/rank badge, recent W/L, win rate, Rating, Swing, K/D, average kills, K/D/A, RWS and ADR. The figures are illustrative. Verify field availability, meaning and completed-match lookback before specifying step 5. [Approved concept](design-concepts/historical-team-stats.png).
- Keep the initial toolchain, module boundaries, SQLite, and local checks defined in the foundation. [Architecture map § Stack](architecture-map.md#stack)

## Dependency graph

```mermaid
flowchart LR
  s1["1 · Establish the scaffold"]
  s2["2 · Verify baseline matchmaking"]
  s3["3 · Link a FACEIT profile once"]
  s4["4 · Show both teams in the Twitch player"]
  s5["5 · Inspect historical player stats"]
  s6["6 · Verify all match modes and recovery"]
  s7["7 · Enable self-serve enrollment"]
  s8["8 · Verify and release the public Twitch extension"]
  s9["9 · Show current-match player stats"]
  s1 -->|Use the backend and test harness to capture evidence| s2
  s2 -->|Use verified nickname resolution and pre-enrolled test profiles| s3
  s3 -->|Select the broadcaster's match using the linked profile| s4
  s4 -->|Use the displayed roster and player identities to open details| s5
  s4 -->|Verify the integrated match discovery and roster lifecycle across modes| s6
  s3 -->|Activate match events for the linked profile| s7
  s5 -->|Exercise the complete baseline viewer experience in Twitch review| s8
  s6 -->|Confirm coverage across the intended match modes and recovery paths| s8
  s7 -->|Allow new broadcasters to configure their channels independently| s8
  s5 -->|Extend the existing player details when live figures become available| s9
```

## Execution path

| Wave | Steps | Zone per step (why parallel-safe) | Unlocks |
|:---:|---|---|---|
| 1 | 1 (complete) | `backend/`, `extension/` | 2 |
| 2 | 2 (complete) | `backend/app/integrations/faceit/`, `docs/faceit-verification.md` | 3 |
| 3 | 3 (complete for local development) | `backend/app/channels/`, `extension/src/config/` | 4, 7 |
| 4 | 4 | `backend/app/matches/`, `backend/app/integrations/faceit/`, `extension/src/viewer/` | 5, 6 |
| 5 | 5, 6 | 5: `backend/app/integrations/faceit/player_stats.py` (new), `extension/src/viewer/`; 6: `backend/app/integrations/faceit/probe.py`, `backend/app/integrations/faceit/webhook_probe.py`, `docs/faceit-verification.md` | 8 after 7 |
| 6 (conditional) | 7 | `backend/app/channels/`, `backend/app/integrations/faceit/`, `extension/src/config/` (final scope after access verification) | 8 |
| 7 (conditional) | 8 | `extension/`, `docs/` | Public release |

Research for step 7 can proceed alongside development. Its implementation and the public-release wave remain conditional on a supported enrollment mechanism. Steps 5 and 6 can be worked in parallel in the named zones. Current-match stats stay outside the waves until a data source is verified and the increment can be sized.

## Shipped

| Step | Shipped | Link |
|---|---|---|
| Establish the scaffold | 2026-12-16 | `d6165dc` scaffold commit, [tasks](features/_scaffold/) |
| Verify baseline FACEIT matchmaking | 2026-12-19 | `c25b3e3` prototype commit, [verification evidence](faceit-verification.md) |
| Link a FACEIT profile once | 2026-12-20 | [Changelog](features/channel-faceit-link/CHANGELOG.md), [local verification](features/channel-faceit-link/verification.md), [PR #1](https://github.com/mykhailo-murat/faceit_lobby_twitch/pull/1) |
| Show both teams in the Twitch player | 2026-12-25 | [Changelog](features/match-roster-overlay/CHANGELOG.md), [local verification](features/match-roster-overlay/verification.md) |
