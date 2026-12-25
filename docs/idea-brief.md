---
status: Draft
owner: Unassigned
updated_at: "2026-12-16"
depth: medium
---

# Idea brief — faceit-lobby-twitch

## 1. Raw idea

> Хочу зробити розширення яке б показувало поточне лоббі гравця на Faceit, який стрімить на Твічу. Тобто це розширення, яке можна додати, наприклад, в OBS для стрімінгу. І воно б брало дані з акаунта Faceit, брати лоббі, в якому знаходиться зараз гравець, і виводити поверх зображення стріма на платформі Twitch інтерактивне вікно, де можна буде побачити зліва і справа по п'ять гравців, наприклад їхні нікнейми і при наведенні буде показана розширена статистика кожного гравця. Тобто дані з лоббі платформи Faceit, але не виходячи з самого Twitch

## 2. Problem

**Owner-reported.** Viewers should be able to see who is playing in the streamer's current FACEIT match and inspect the players' historical stats without leaving Twitch. From game start, the viewer should be able to reveal either complete team of five.

**Owner-approved presentation update (2026-12-20).** When historical statistics are introduced, opening a team panel by hovering its desktop team icon or selecting the team on mobile immediately reveals compact statistic cards for all five players in source order. No further per-player hover, click or tap is required. The approved concept expands the desktop team panel to approximately 40% of video width to keep the cards readable. Mobile uses a vertical card list in the existing extension area, with scrolling when needed. The linked player remains visibly highlighted. The visual examples are illustrative. The available provider fields, lookback period and metric definitions remain to be verified and agreed.

[Approved team-statistics concept](design-concepts/historical-team-stats.png).

## 3. Users

**Owner-reported.** FACEIT CS2 streamers install the extension and link their profile once. Viewers interact with the overlay independently. The first public release targets regular matchmaking, club matches, and tournaments.

## 4. Why now

No deadline or external trigger was established.

## 5. Out of scope

The agreed first release starts at game start. Manual match links are outside the agreed workflow. If FACEIT provides current-match stats only after the match ends, release with rosters and historical stats and add live figures once a source is available. Direct team-statistics presentation on desktop and mobile is approved. The exact historical fields, definitions, completed-match window and provider availability remain open.

## 6. Risks

- **Source-verified.** FACEIT documents user-scoped match events and roster lookup by match ID. Its API reference describes player and match statistics. The inspected documentation does not establish when the full roster first becomes available or whether per-player match stats update during play. [FACEIT Webhooks](https://docs.faceit.com/docs/webhooks/#events) · [FACEIT Data API](https://docs.faceit.com/docs/data-api/data/)
- **Source-verified.** Twitch supports interactive video overlays and requires review before public release. OBS Browser Source renders a web page into the streamer’s scene. The Twitch overlay is the proposed surface for independent viewer interaction. [Twitch overlay guidelines](https://dev.twitch.tv/docs/extensions/designing/#video-overlay-extensions) · [Twitch release process](https://dev.twitch.tv/docs/extensions/life-cycle/) · [OBS Browser Source](https://obsproject.com/kb/browser-source)
- **Independent critique.** A missed event could leave the roster empty or stale, a static user-subscription workflow could require developer intervention for every channel, and stream delay could make the overlay show a different match from the video. These are test scenarios. Documentation reviewed on 2026-12-16. [FACEIT subscription scopes](https://docs.faceit.com/docs/webhooks/#user) · [Twitch Hosted Test and Review](https://dev.twitch.tv/docs/extensions/life-cycle/#moving-from-hosted-test-to-review)

## 7. Recommendation

**Outcome** `needs-evidence`

The owner accepted testing regular matchmaking first, followed by a club match and a tournament match. Measure when the match ID and all ten nicknames become available relative to game start, whether stats change during play, and whether the roster clears at match end. Keep all three match types in scope for the first public release.

The baseline matchmaking verification succeeded for manually enrolled test players. The owner agreed that channel linking and the viewer experience can move into development while club/tournament coverage and automatic player enrollment remain release prerequisites. See the [development sequencing decision](faceit-verification.md#development-sequencing-decision).

## 8. Open questions

| Unknown | Consequence and verification | Owner |
|---|---|---|
| Does automatic detection provide the full roster at game start across all three match types? | **Blocking.** Compare API timestamps and rosters with actual game start. Include consecutive matches and joining the stream mid-match. | Unassigned |
| Can another streamer install and link a profile without developer intervention? | **Blocking.** Verify supported FACEIT subscription limits and test onboarding on a second channel. | Unassigned |
| Are current-match stats available during gameplay? | **Has an agreed fallback.** Compare the stats response during and after a real match. | Unassigned |
| Does the overlay stay in sync with delayed video? | **Release verification.** Compare the roster with the video in two independent Twitch viewer sessions. | Unassigned |
