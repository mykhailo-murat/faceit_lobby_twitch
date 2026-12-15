---
status: living
updated_at: "2026-12-16"
---

# Roadmap — faceit-lobby-twitch

This roadmap decomposes the product into observable increments. Scope and timing estimates can change as the FACEIT evidence becomes available.

## Destination

A publicly installable Twitch extension lets a broadcaster link a FACEIT profile once so viewers can see both CS2 5×5 teams from game start in regular matchmaking, clubs, and tournaments and inspect player stats without leaving Twitch.

## Steps

| # | Step | Source | Size | Status |
|---|---|---|:---:|---|
| 1 | Establish the scaffold. The backend boots, both Twitch views build, and local checks and SQLite migrations run. | [Architecture map § Stack](architecture-map.md#stack) | S | idea |
| 2 | Verify FACEIT data on real matches. Record automatic match discovery, roster timing and cleanup, and the availability of live stats in regular matchmaking, then in a club and a tournament. Check whether onboarding can work on a second channel without developer enrollment. | [Idea brief § 7. Recommendation](idea-brief.md#7-recommendation) and [§ 8. Open questions](idea-brief.md#8-open-questions) | M | idea |
| 3 | Link a FACEIT profile once. A broadcaster configures the channel and the association survives a backend restart. | [Idea brief § 3. Users](idea-brief.md#3-users) | M | idea |
| 4 | Show both teams in the Twitch player. Viewers see the ten nicknames for the linked broadcaster's current match from game start in all three supported modes. | [Idea brief § 2. Problem](idea-brief.md#2-problem) and [§ 3. Users](idea-brief.md#3-users) | M | idea |
| 5 | Inspect historical player stats. Each viewer can open a player's FACEIT stats independently inside the overlay. | [Idea brief § 2. Problem](idea-brief.md#2-problem) and [§ 5. Out of scope](idea-brief.md#5-out-of-scope) | S | idea |
| 6 | Verify and release the public Twitch extension. Exercise independent viewer interactions and delayed video in hosted testing, submit for Twitch review, and make the approved extension publicly installable. | [Idea brief § 3. Users](idea-brief.md#3-users), [§ 6. Risks](idea-brief.md#6-risks), and [§ 8. Open questions](idea-brief.md#8-open-questions) | M | idea |
| 7 | Show current-match player stats → see [Not yet specified](#not-yet-specified). | [Idea brief § 5. Out of scope](idea-brief.md#5-out-of-scope) and [§ 8. Open questions](idea-brief.md#8-open-questions) | fog | idea |

## Not yet specified

| Area | What we'd have to learn | Blocks | How it gets sharpened |
|---|---|:---:|---|
| Current-match player stats | Which supported source can provide useful per-player figures during play, and at what freshness and coverage across the three match types. | 7 | Compare responses with actual match progress during and after live games. If an in-game source is verified, define and size the increment and revisit release sequencing. If FACEIT only provides figures after the match, proceed with the agreed roster and historical-stats release and add live figures once a source is available. |

## Out of scope

- Manual entry of a FACEIT match link. Streamers link a profile once and the extension identifies each match automatically.
- Coverage before game start. The agreed viewer experience begins at game start.

## Open decisions

| # | Question | Type | Owner | Blocks |
|---|---|:---:|:---:|:---:|
| D1 | For each match type, when is the correct full roster observable relative to game start, and can detection recover from joining mid-match, missed events, or consecutive matches? | prototype | agent | 4 |
| D2 | What FACEIT access and subscription constraints apply to self-serve profile associations, and can a second broadcaster complete setup without developer intervention? | prototype | agent | 3, 6 |
| D3 | Which supported source exposes per-player figures during actual gameplay? | prototype | agent | 7 |
| D4 | Which historical fields should the first player card show, and is mobile support part of the first release? | grilling | human | 5, 6 |
| D5 | With two independent viewers and delayed video, what timing behavior keeps the roster aligned with the match each viewer is watching? | prototype | agent | 6 |

## Decisions so far

- Verify regular matchmaking, then a club match and a tournament match before specifying the viewer and broadcaster features. [Idea brief § 7. Recommendation](idea-brief.md#7-recommendation)
- Ship rosters and historical stats if FACEIT only exposes current-match figures after the game ends. [Idea brief § 5. Out of scope](idea-brief.md#5-out-of-scope)
- Keep the initial toolchain, module boundaries, SQLite, and local checks defined in the foundation. [Architecture map § Stack](architecture-map.md#stack)

## Dependency graph

```mermaid
flowchart LR
  s1["1 · Establish the scaffold"]
  s2["2 · Verify FACEIT data on real matches"]
  s3["3 · Link a FACEIT profile once"]
  s4["4 · Show both teams in the Twitch player"]
  s5["5 · Inspect historical player stats"]
  s6["6 · Verify and release the public Twitch extension"]
  s7["7 · Show current-match player stats"]
  s1 -->|Use the backend and test harness to capture evidence| s2
  s2 -->|Confirm supported onboarding and match discovery before specification| s3
  s3 -->|Select the broadcaster's match using the linked profile| s4
  s4 -->|Use the displayed roster and player identities to open details| s5
  s5 -->|Exercise the agreed baseline viewing experience in Twitch review| s6
  s5 -->|Extend the existing player details with current-match figures| s7
```

## Execution path

| Wave | Steps | Zone per step (why parallel-safe) | Unlocks |
|:---:|---|---|---|
| 1 | 1 | `backend/` (new), `extension/` (new) | 2 |
| 2 | 2 | `backend/app/integrations/faceit/` (new), `docs/` | 3 |
| 3 | 3 | `backend/app/channels/` (new), `extension/src/config/` (new) | 4 |
| 4 | 4 | `backend/app/matches/` (new), `extension/src/viewer/` (new) | 5 |
| 5 | 5 | `backend/app/integrations/faceit/` (new), `extension/src/viewer/` (new) | 6 |
| 6 | 6 | `extension/` (new), `docs/` | Public release |

The confirmed waves are sequential through public release. Current-match stats stay outside the waves until a data source is verified and the increment can be sized.

## Shipped

| Step | Shipped | Link |
|---|---|---|
