# Changelog — match-roster-overlay

## match-roster-overlay — Team rosters on Twitch

**2026-12-25**

Viewers can see both teams in the current FACEIT CS2 match during the stream. The extension highlights the linked player's nickname. The streamer only needs to link a registered profile once.

On desktop, hover over an icon at the edge of the video. On mobile, open the extension and tap a team name. The rosters disappear automatically when the match ends.

The server stores [FACEIT events](adr/0003-persist-notifications-before-acknowledging-delivery.md) and [verifies the match](adr/0005-schedule-bounded-match-verification-in-ebs.md) before displaying a confirmed roster. Both interfaces [poll channel state every three seconds](adr/0002-poll-channel-roster-state-every-three-seconds.md) via `GET /api/v1/channels/{channel_id}/match-roster`. [Specification](spec.md) · [Verification](verification.md)

## Operational notes

- Back up the database before deployment and apply Alembic migrations 0003–0009 with `python -m alembic -c backend/alembic.ini upgrade head`.
- Register the HTTPS endpoint `POST /api/v1/matches/faceit/webhook` for pre-enrolled players. Set `FACEIT_LOBBY_WEBHOOK_TOKEN` on the server and the matching `X-Faceit-Webhook-Token` header in FACEIT App Studio. Configure `FACEIT_API_KEY`, allowed CORS origins and `VITE_EBS_ORIGIN`.
- To roll back, stop processing events, restore the previous EBS and extension versions and restore the database backup. Recover changes made after the backup separately.

## Acceptance criteria delivered

- AC-01 — The roster appears automatically once gameplay is confirmed.
- AC-01b — The EBS rechecks a known match within the retry limit.
- AC-02 — Rosters stay hidden during preparation.
- AC-03 — Two icons appear at the video edges with both panels closed.
- AC-03b — Hovering opens a panel about 20% of the video width with five nicknames in FACEIT order.
- AC-03c — On mobile, selecting a team displays its five players.
- AC-04 — On re-entry, the current roster is available with both panels closed.
- AC-05 — The panel stays open while the pointer is over the icon or panel.
- AC-05b — Selecting, switching and closing a roster affects only the current viewer.
- AC-06 — Match completion removes the roster and closes the panels.
- AC-07 — Late events cannot restore a completed match.
- AC-07b — A later confirmed start supersedes the previous match.
- AC-08 — Replacing or unlinking the profile clears the previous channel roster.
- AC-09 — The viewer token limits access to its channel.
- AC-10 — The EBS rejects invalid notifications and logs the reason.
- AC-11 — Incomplete or contradictory rosters stay hidden.
- AC-12 — The interface distinguishes an absent match from a temporary failure.
- AC-12b — During a failure, the last confirmed roster remains available for up to 60 seconds.
- AC-13 — Participants' channels show the same team order and highlight their own linked player.
