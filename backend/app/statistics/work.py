import json
from dataclasses import dataclass
from uuid import uuid4

from sqlalchemy import or_, select

from app.matches.intake_repository import durable_write
from app.statistics.models import PlayerStats, Snapshot


@dataclass(frozen=True)
class Claim:
    match_id: str
    player_id: str
    generation: int
    start: int | None
    token: str
    attempts: int
    progress: dict
    pool: list


def claim(sessions, now):
    with durable_write(sessions) as session:
        row = session.scalar(select(PlayerStats).where(or_(
            (PlayerStats.work_state == "pending") & (PlayerStats.next_due_at_ms <= now),
            (PlayerStats.work_state == "claimed") & (PlayerStats.claim_until_ms <= now),
        )).order_by(PlayerStats.next_due_at_ms, PlayerStats.faceit_match_id, PlayerStats.faceit_player_id).limit(1))
        if row is None:
            return None
        snapshot = session.get(Snapshot, row.faceit_match_id)
        row.work_state = "claimed"
        row.claim_token = uuid4().hex
        row.claim_until_ms = now + 60000
        row.attempt_count += 1
        return Claim(row.faceit_match_id, row.faceit_player_id, snapshot.generation,
                     snapshot.gameplay_started_at, row.claim_token, row.attempt_count,
                     json.loads(row.progress or "{}"), json.loads(snapshot.map_pool or "[]"))


def settle(sessions, job, now, *, outcome=None, progress=None, retry=None, failed=False):
    with durable_write(sessions) as session:
        snapshot = session.get(Snapshot, job.match_id)
        row = session.get(PlayerStats, (job.match_id, job.player_id))
        if (not row or not snapshot or snapshot.generation != job.generation
                or snapshot.gameplay_started_at != job.start or row.work_state != "claimed"
                or row.claim_token != job.token or row.claim_until_ms <= now):
            return False
        row.claim_token = row.claim_until_ms = None
        if outcome is None:
            row.progress = json.dumps(progress)
            row.work_state = "pending"
            row.next_due_at_ms = retry if retry is not None else now
            if retry is None:
                row.attempt_count = 0
            return True
        row.work_state = "dead_letter" if failed else "done"
        row.outcome = json.dumps(outcome)
        row.progress = row.next_due_at_ms = None
        for name, value in (progress or {}).get("profile", {}).items():
            if name in ("avatar_url", "country", "elo", "skill_level"):
                setattr(row, name, value)
        session.flush()
        players = list(session.scalars(select(PlayerStats).where(PlayerStats.faceit_match_id == job.match_id)))
        if (snapshot.gameplay_started_at is not None and snapshot.published_at_ms is None
                and len(players) == 10 and all(p.work_state in ("done", "dead_letter") for p in players)
                and {(p.team_position, p.player_position) for p in players}
                == {(i, j) for i in (1, 2) for j in range(1, 6)}):
            snapshot.published_at_ms = now
        return True
