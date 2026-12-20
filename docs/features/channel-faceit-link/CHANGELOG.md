# Changelog — channel-faceit-link

## channel-faceit-link — Persistent FACEIT profile configuration

**2026-12-20 · Development increment**

**What** — Broadcasters can find an eligible FACEIT profile by nickname, preview its canonical identity, explicitly confirm the link, reopen the saved configuration, replace the profile, or unlink it. The current association survives a backend restart. Each channel has its own association, and different channels can link the same player independently.

**Why** — Future match discovery needs a stable FACEIT Player ID for each Twitch channel. The [specification](spec.md) defines the broadcaster workflow and its authorization boundaries. The accepted decisions establish [Twitch owner-token verification](adr/0001-verify-twitch-extension-jwt.md), [one current link per channel](adr/0002-store-one-current-link-per-channel.md), [signed expiring selection proofs](adr/0003-sign-expiring-profile-previews.md), [bounded FACEIT verification](adr/0004-bound-asynchronous-faceit-verification.md), and [per-channel verification limits](adr/0005-limit-verification-per-channel-in-memory.md).

**How to use** — Open the extension configuration as the channel owner, enter a FACEIT nickname and select Search. Check the returned profile and its CS2 eligibility, then select Confirm profile. Use Change profile to replace it or Unlink to remove the displayed association. During the test phase, live match tracking requires manual match-event enrollment. The [API contract](contracts/openapi.yaml) exposes the same private operations under `/api/v1/channels/{channel_id}/faceit-link` and its `/preview` endpoint.

**Operational notes**

- Migration: apply Alembic revision `0002` with `python -m alembic -c backend/alembic.ini upgrade head` before starting the EBS. It creates `channel_links` on the configured database. Use durable storage for hosted testing.
- Runtime: configure `TWITCH_EXTENSION_SECRET`, `FACEIT_LOBBY_PREVIEW_SECRET`, `FACEIT_API_KEY`, `FACEIT_LOBBY_CORS_ORIGINS` and `FACEIT_LOBBY_DATABASE_URL` on the EBS. Build the extension with the appropriate `VITE_EBS_ORIGIN`. See [configuration instructions](../../../CLAUDE.md#channel-faceit-configuration).
- Test topology: use a single EBS process. The provisional limit is ten external verification requests per channel in a rolling minute for both lookup and confirmation. Preview proofs expire after ten minutes. Review shared quota enforcement before a multi-worker deployment.
- Rollback: redeploy the previous backend and extension version. If reversing the schema is necessary, back up channel associations before running `python -m alembic -c backend/alembic.ini downgrade 0001`; revision `0002` drops the channel-links table during downgrade.

**Acceptance criteria delivered** — All 23 criteria have local implementation and verification coverage, including eligible preview and explicit confirmation (AC-01–AC-07), resilient saved-state reads and reconciliation (AC-08–AC-10b), replacement and unlink (AC-11–AC-15), and channel/role isolation (AC-16–AC-18). See [verification evidence](verification.md) and the [PASS review](_review/review-2026-12-20.md).

**Ship verification — 2026-12-20**

- Backend: 73 regular tests passed, including native SQLite integration, restart integrity (30/30) and failure preservation (50/50). Six opt-in deadline scenarios passed separately (180 authorized verifications, maximum 9.914 s). The first concurrent gate run exceeded the replacement p95 threshold (926.9 ms). The full sequential rerun passed with p95 read 26.7 ms, save 194.8 ms, replace 190.5 ms and unlink 192.0 ms. Peak provider concurrency was ten.
- Frontend: all 40 tests passed, including the rendered configuration journey through the actual local EBS. Backend and frontend lint, backend wheel, TypeScript checks and production frontend build passed. Docker-backed checks were unavailable because the Docker daemon was unavailable.
- Live local HTTP smoke against Uvicorn, migrated disposable SQLite and controlled FACEIT responses observed AC-01/AC-04 (trimmed eligible lookup and durable explicit confirmation), AC-03 (ineligible preview with no proof), AC-11/AC-14b (replacement and preserved newer link after a 409 stale unlink), AC-16/AC-17/AC-18 (403 denial and isolated second-channel state), AC-08 (reopened link after full EBS restart), and AC-14 (unconfigured state after confirmed removal and another restart). Synthetic signed Twitch tokens were used. Earlier live FACEIT Data API checks remain documented in [verification evidence](verification.md#real-faceit-provider-verification).

**Release status** — Development increment ready for merge review after local verification. Hosted Twitch owner/viewer authorization and iframe acceptance still require a configured test extension and HTTPS EBS. Independent security design review, self-serve enrollment, aggregate provider quota validation and production availability targets remain tracked release dependencies. See [verification evidence](verification.md#hosted-acceptance-and-release-dependencies) and the [roadmap](../../roadmap.md).
