# FACEIT match data verification

Status: baseline matchmaking verification complete (roadmap step 2). Recovery and club/tournament coverage, self-serve enrollment, and current-match statistics remain open.

## Initial matchmaking evidence

The test profile is [aIaska-](https://www.faceit.com/en/players/aIaska-). The official Data API returned 20 matches started within the preceding 24 hours on 2026-12-19.

| Observation | Result |
|---|---|
| Player lookup by nickname | HTTP 200, profile resolved |
| Latest match in player history at 10:53 UTC | `1-d29f0439-769f-4ff4-9c3e-ca513260039c`, finished |
| Competition | Europe 5v5 Queue |
| API timestamps for that match | Started 03:42:43 UTC, finished 04:14:55 UTC |
| Match details | HTTP 200, two rosters of five |
| Match statistics | HTTP 200, ten player records, including kills, deaths, assists, ADR, and K/D |

These are observations made after the match completed. They establish a baseline for the response format.

## Live match comparison

The owner reported a game in progress and supplied [its match room](https://www.faceit.com/en/cs2/room/1-c4029b50-0d19-4cc9-bca8-1de0016f9b15). At 10:54:36 UTC, the official match details endpoint returned `ONGOING`, with a complete roster of five players per team. The match's reported start time was 10:36:54 UTC. The player history endpoint still returned the preceding finished match, and the match statistics endpoint returned HTTP 404. The same result was observed at 10:55:35 UTC.

The owner described the game as a hub match. The Data API reports `competition_type=matchmaking` and `competition_name=Europe 5v5 Queue`. The player's two listed CS2 hubs returned no ongoing matches when queried, and neither hub ID matched the current match's competition ID. The hub classification remains unconfirmed.

This establishes that, for the observed live match, player history alone did not discover the current match even though a complete roster was accessible by ID.

## Second profile

At 10:58 UTC, the owner switched the investigation to [-Thunder-](https://www.faceit.com/en/players/-Thunder-). The history endpoint returned `1-bd6835e5-ceb1-408e-b2e9-639e25465f52` as the newest match, started at 10:08:28 UTC and finished at 10:48:34 UTC. Match details and stats confirmed two complete rosters and statistics for all ten players. The five CS2 hubs listed for this profile returned no ongoing matches. The one-hour capture started at 10:58:18 UTC, with log `.faceit-probe/thunder-20261219T105817Z.jsonl`.

At 10:59:07 UTC, the owner supplied [a second live match room](https://www.faceit.com/en/cs2/room/1-1f7bb020-0814-458d-8264-b2f056b36c7b). The official details endpoint reported an ongoing Europe 5v5 Queue match (`competition_type=matchmaking`) which started at 10:57:45 UTC. Both full rosters were already present, including the target player. Player history did not include this match, and its statistics endpoint returned HTTP 404. This reproduces the first live comparison on another profile, approximately 82 seconds after the reported match start. The live capture started at 10:59:33 UTC, with log `.faceit-probe/thunder-live-20261219T105932Z.jsonl`.

## Running the probe

Place the server-side `FACEIT_API_KEY` in the root `.env` or in the environment. From the repository root run:

```powershell
Set-Location backend
python -m app.integrations.faceit.probe aIaska- --interval 20 --duration 14400
```

The probe logs observations under `.faceit-probe/`, which is ignored by Git. It polls player history, requests details and statistics for newly observed matches, and continues checking nonterminal matches. Use `--duration 0` to take one sample. An optional `--match-id` lets the probe compare a match found from an independent source with the history response.

The first capture started at 10:53:06 UTC on 2026-12-19. Its initial log is `.faceit-probe/aIaska-20261219T105306Z.jsonl`. At 10:55:35 UTC, the capture was restarted with the independently observed active match ID to keep polling its details, stats, and the player's history. The live log is `.faceit-probe/aIaska-live-20261219T105534Z.jsonl`.

## Webhook capture

Run the separate diagnostic receiver from `backend/`:

```powershell
python -m uvicorn app.integrations.faceit.webhook_probe:create_app --factory --host 127.0.0.1 --port 8765 --no-access-log
```

The receiver creates or reads the dedicated token in `.faceit-probe/webhook-token.txt`. It accepts authenticated JSON POST requests on `/faceit/webhook` and appends payloads and receipt timestamps to `.faceit-probe/webhook-events.jsonl`. A Cloudflare Quick Tunnel forwards the temporary HTTPS callback to the isolated receiver.

The local health check returned HTTP 200, an unauthenticated POST returned 401, and an authenticated synthetic POST returned 204 and was logged. The public tunnel health check returned 200 and its unauthenticated POST returned 401. Actual FACEIT delivery was subsequently verified below.

In FACEIT App Studio, create a user-scoped subscription for a static list of other users. Add the two test player IDs, select the match creation and lifecycle events, configure the callback URL, and set the header name `X-Faceit-Webhook-Token` with the dedicated token from the local file. Compare the received match IDs and timestamps with the history and direct-match probes.

The owner confirmed creation of the subscription on 2026-12-19. At 11:13 UTC, the tunnel and receiver were still running, both observed matches were ongoing, and no actual FACEIT delivery had been logged. The synthetic local test remains distinguishable as `event=probe_test`.

### First verified FACEIT delivery

On 2026-12-19, the user-scoped subscription delivered `match_status_finished` for aIaska-'s active match (`1-c4029b50-0d19-4cc9-bca8-1de0016f9b15`). The event timestamp and the match details endpoint both indicate a finish at 11:31:15 UTC; the receiver recorded the webhook at 11:31:16.510559 UTC. The webhook body includes the match ID at `payload.id` and a `teams` field.

The 20-second history poll first observed the match at 11:31:27 UTC, as finished. The next details and stats requests confirmed two full rosters and 10 players with stats at 11:31:28 UTC. Before completion, 104 requests to the match stats endpoint returned HTTP 404. This verifies notification transport for a manually enrolled player and the observed match-finish transition.

Later deliveries verified creation and ready notifications. -Thunder-'s next match (`1-0fc961c6-77c0-4abf-975c-df91d153de80`) emitted `match_object_created` at 11:36:47 UTC, `match_status_configuring` at 11:37:21 UTC, and `match_status_ready` at 11:37:22 UTC, all received approximately one second later. The ready payload contained the player's ID within a team's roster. Match details reported game start at 11:40:15 UTC. aIaska-'s next match (`1-48890613-e476-4e22-aa2d-1c21844b7c23`) emitted `match_object_created` at 11:42:05 UTC and started at 11:45:30 UTC. Both new match IDs were absent from the latest sampled player histories during play. Creation events contained a match ID but no populated `teams` value. Direct match lookup subsequently returned both full rosters. This confirms that the static user subscription can discover a new match before gameplay starts.

## Self-serve onboarding constraint

The final Twitch extension must allow a broadcaster to link a FACEIT account once by nickname or FACEIT login and then discover their matches without developer enrollment. Nickname lookup has already resolved both test users to stable player IDs.

FACEIT's public documentation describes user-scoped webhook subscriptions as a static list configured in App Studio. No public subscription-management API was found in the reviewed developer documentation. FACEIT Connect provides OAuth account linking, but its [published OpenID configuration](https://api.faceit.com/auth/v1/openid_configuration) advertises only `openid`, `profile`, `email`, and `membership` scopes. Automatic webhook enrollment for an authenticated user remains unverified.

The owner checked App Studio and reported that the `Game` subscription type is unavailable for this application. Both directly observed matches report the public FACEIT organizer (`organizer_id=faceit`). The organizer subscription form requires a GUID and rejected that ID. Official organizer lookups by both ID and name returned `faceit` and no alternate GUID. The search endpoint returned distinct branded organizers with their own IDs. The organizer-wide experiment for these matchmaking events is therefore blocked in the current portal configuration.

Before releasing public self-serve onboarding, verify with FACEIT whether it offers an eligible game- or organizer-wide subscription, a supported dynamic subscription-management API, or another supported current-match discovery method. The static test subscription supports development and testing with pre-enrolled players.

At 11:26 UTC, the two directly identified matches were still ongoing. The official player details endpoints contained no current-match or presence fields, and the player search endpoint returned an empty `status` for both profiles. Neither contained the known active match ID.

The third-party service [FACEITSync](https://faceitsync.com/en/live-match-tracking) publicly describes automatic start/end notifications for linked accounts with periodic API reconciliation. Its [account connection guide](https://faceitsync.com/en/docs/account-settings/account-connections) describes standard FACEIT sign-in. This shows a comparable service claims to deliver self-serve live tracking; its subscription enrollment mechanism and access level are not public. Ask FACEIT's developer team whether equivalent access is available for this extension before selecting a production integration.

### FACEITSync investigation

- The [account creation guide](https://faceitsync.com/en/docs/getting-started/creating-your-account) describes a one-time background activation lasting a few minutes after linking. Automatic predictions begin when activation completes. The service requests identity and public profile information and supports Steam sign-in as an alternative way to resolve a FACEIT profile.
- Its [data freshness guide](https://faceitsync.com/en/docs/getting-started/when-your-stats-are-not-current) describes distinct behavior for linked and unregistered accounts. Linked accounts receive FACEIT notifications within seconds; unregistered players are refreshed periodically and do not receive those messages. This points to account enrollment on the service side rather than a game-wide feed for freely selected nicknames.
- Its [live tracking page](https://faceitsync.com/en/live-match-tracking) states that FACEIT sends start/end messages for linked accounts, with API reconciliation every three minutes. Its [public GitHub repository](https://github.com/IPMedien/FACEITSync) contains a README rather than implementation code and states that FACEITSync is authorized to use the FACEIT API for match and demo access. The statement does not establish which webhook access or subscription management facilities it has.

Likely architecture, inferred from the above: resolve identity, activate event tracking for that player in a background enrollment step, ingest match lifecycle notifications, then reconcile terminal state and details through the Data API. The exact mechanism that performs enrollment is still unknown. Ask FACEIT specifically about automatic registration of player IDs for webhook events, or a partner-level match event stream. The Steam alternative also suggests that the enrollment is separate from the user's FACEIT OAuth consent.

The [official FACEIT Developer Discord](https://discord.com/invite/xXMnwqe) is the support channel linked from [Getting help](https://docs.faceit.com/getting-started/intro/getting-help/). No public application form for additional match webhook enrollment access was found. The support request should describe the working user-scoped callback, the lack of active matches in player history, the unavailable Game scope, and the `faceit` organizer ID rejected by the GUID-only subscription field. Request a documented API to enroll and remove individual linked player IDs, or eligibility and instructions for an approved match event feed supporting CS2 matchmaking, clubs, and tournaments.

The owner posted a support question and reported the response that no other way to manage users is currently available. This further limits the documented self-serve path. The responder's role and whether this applies to specially approved partner integrations have not been established. FACEITSync's actual enrollment implementation remains unverified.

## Development sequencing decision

The owner agreed to continue developing the local and hosted test experience using manually pre-enrolled FACEIT players. The verified matchmaking webhook flow is sufficient to develop channel linking, match state, the roster overlay, and historical player cards. Club and tournament coverage and recovery remain required before release. Automatic enrollment of new players must be solved before the public extension is made installable. The development experience may use the confirmed static subscription until then.

## Evidence still required

- Verify roster timing and match detection for club and tournament matches, including mid-match startup and recovery after missed webhook events.
- Verify automatic self-serve enrollment and removal for a newly linked player without developer intervention.
- Investigate a supported source for current-match per-player figures while gameplay is in progress. The observed Data API stats endpoint became usable at match completion.

References: [FACEIT Data API](https://docs.faceit.com/api/data/) and [FACEIT Webhooks](https://docs.faceit.com/docs/webhooks/).
