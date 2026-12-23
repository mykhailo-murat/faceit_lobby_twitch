"""Persistence mappings for canonical FACEIT match state and verification work."""

from sqlalchemy import (
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Match(Base):
    __tablename__ = "matches"

    faceit_match_id: Mapped[str] = mapped_column(Text, primary_key=True)
    lifecycle_state: Mapped[str] = mapped_column(Text)
    gameplay_started_at: Mapped[int | None] = mapped_column(Integer)
    roster_valid: Mapped[int] = mapped_column(Integer)
    last_eligible_verified_at_ms: Mapped[int | None] = mapped_column(Integer)
    first_failure_at_ms: Mapped[int | None] = mapped_column(Integer)
    terminal_observed_at_ms: Mapped[int | None] = mapped_column(Integer)
    requires_recheck: Mapped[int] = mapped_column(Integer)


class MatchTeam(Base):
    __tablename__ = "match_teams"

    faceit_match_id: Mapped[str] = mapped_column(Text, ForeignKey("matches.faceit_match_id"), primary_key=True)
    team_position: Mapped[int] = mapped_column(Integer, primary_key=True)
    team_name: Mapped[str | None] = mapped_column(Text)


class MatchRosterPlayer(Base):
    __tablename__ = "match_roster_players"
    __table_args__ = (
        UniqueConstraint("faceit_match_id", "team_position", "player_position"),
        ForeignKeyConstraint(
            ["faceit_match_id", "team_position"],
            ["match_teams.faceit_match_id", "match_teams.team_position"],
        ),
    )

    faceit_match_id: Mapped[str] = mapped_column(Text, primary_key=True)
    faceit_player_id: Mapped[str] = mapped_column(Text, primary_key=True)
    team_position: Mapped[int] = mapped_column(Integer)
    player_position: Mapped[int] = mapped_column(Integer)
    nickname: Mapped[str] = mapped_column(Text)


class PlayerMatchSelection(Base):
    __tablename__ = "player_match_selections"
    __table_args__ = (Index("ix_player_match_selections_latest_match", "latest_faceit_match_id"),)

    faceit_player_id: Mapped[str] = mapped_column(Text, primary_key=True)
    latest_faceit_match_id: Mapped[str] = mapped_column(Text, ForeignKey("matches.faceit_match_id"))
    latest_started_at: Mapped[int] = mapped_column(Integer)


class SupersededPlayerMatch(Base):
    __tablename__ = "superseded_player_matches"

    faceit_match_id: Mapped[str] = mapped_column(Text, ForeignKey("matches.faceit_match_id"), primary_key=True)
    faceit_player_id: Mapped[str] = mapped_column(Text, primary_key=True)


class MatchEventReceipt(Base):
    __tablename__ = "match_event_receipts"
    __table_args__ = (
        Index("ix_match_event_receipts_match_source_time", "faceit_match_id", "source_timestamp_ms"),
    )

    event_key: Mapped[str] = mapped_column(Text, primary_key=True)
    faceit_match_id: Mapped[str] = mapped_column(Text, ForeignKey("matches.faceit_match_id"))
    event_type: Mapped[str] = mapped_column(Text)
    source_event_id: Mapped[str | None] = mapped_column(Text)
    source_timestamp_ms: Mapped[int | None] = mapped_column(Integer)
    received_at_ms: Mapped[int] = mapped_column(Integer)


class MatchVerificationWork(Base):
    __tablename__ = "match_verification_work"
    __table_args__ = (
        Index(
            "ix_match_verification_work_due", "work_state", "claimed_generation",
            "next_due_at_ms", "faceit_match_id",
        ),
        Index("ix_match_verification_work_recovery_pending", "recovery_pending"),
    )

    faceit_match_id: Mapped[str] = mapped_column(Text, ForeignKey("matches.faceit_match_id"), primary_key=True)
    work_state: Mapped[str] = mapped_column(Text)
    generation: Mapped[int] = mapped_column(Integer)
    claimed_generation: Mapped[int | None] = mapped_column(Integer)
    observation_started_at_ms: Mapped[int | None] = mapped_column(Integer)
    next_due_at_ms: Mapped[int | None] = mapped_column(Integer)
    consecutive_failures: Mapped[int] = mapped_column(Integer)
    last_outcome: Mapped[str] = mapped_column(Text)
    candidate_membership_verified_at_ms: Mapped[int | None] = mapped_column(Integer)
    pending_observation: Mapped[str | None] = mapped_column(Text)
    recovery_pending: Mapped[int] = mapped_column(Integer, server_default=text("0"))


class MatchCandidatePlayer(Base):
    __tablename__ = "match_candidate_players"
    __table_args__ = (
        Index("ix_match_candidate_players_player", "faceit_player_id", "faceit_match_id"),
    )

    faceit_match_id: Mapped[str] = mapped_column(Text, ForeignKey("matches.faceit_match_id"), primary_key=True)
    faceit_player_id: Mapped[str] = mapped_column(Text, primary_key=True)
