"""Durable work and immutable match statistics."""

from sqlalchemy import (
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Snapshot(Base):
    __tablename__ = "match_stats_snapshots"

    faceit_match_id: Mapped[str] = mapped_column(Text, ForeignKey("matches.faceit_match_id"), primary_key=True)
    generation: Mapped[int] = mapped_column(Integer)
    gameplay_started_at: Mapped[int | None] = mapped_column(Integer)
    map_pool_version: Mapped[str | None] = mapped_column(Text)
    map_pool: Mapped[str | None] = mapped_column(Text)
    team_names: Mapped[str | None] = mapped_column(Text)
    published_at_ms: Mapped[int | None] = mapped_column(Integer)


class PlayerStats(Base):
    __tablename__ = "match_stats_players"
    __table_args__ = (
        UniqueConstraint("faceit_match_id", "team_position", "player_position"),
        Index("ix_match_stats_players_due", "work_state", "next_due_at_ms", "faceit_match_id", "faceit_player_id"),
        Index("ix_match_stats_players_lease", "claim_until_ms"),
    )

    faceit_match_id: Mapped[str] = mapped_column(
        Text, ForeignKey("match_stats_snapshots.faceit_match_id"), primary_key=True,
    )
    faceit_player_id: Mapped[str] = mapped_column(Text, primary_key=True)
    team_position: Mapped[int | None] = mapped_column(Integer)
    player_position: Mapped[int | None] = mapped_column(Integer)
    nickname: Mapped[str] = mapped_column(Text)
    avatar_url: Mapped[str | None] = mapped_column(Text)
    country: Mapped[str | None] = mapped_column(Text)
    elo: Mapped[int | None] = mapped_column(Integer)
    skill_level: Mapped[int | None] = mapped_column(Integer)
    work_state: Mapped[str] = mapped_column(Text)
    attempt_count: Mapped[int] = mapped_column(Integer)
    next_due_at_ms: Mapped[int | None] = mapped_column(Integer)
    claim_token: Mapped[str | None] = mapped_column(Text)
    claim_until_ms: Mapped[int | None] = mapped_column(Integer)
    progress: Mapped[str | None] = mapped_column(Text)
    outcome: Mapped[str | None] = mapped_column(Text)


class Publication(Base):
    __tablename__ = "channel_stats_publications"
    __table_args__ = (
        ForeignKeyConstraint(
            ["faceit_match_id", "faceit_player_id"],
            ["match_stats_players.faceit_match_id", "match_stats_players.faceit_player_id"],
        ),
        Index("ix_channel_stats_publications_player", "faceit_match_id", "faceit_player_id"),
    )

    twitch_channel_id: Mapped[str] = mapped_column(
        Text, ForeignKey("channel_links.twitch_channel_id"), primary_key=True,
    )
    faceit_player_id: Mapped[str] = mapped_column(Text)
    link_token: Mapped[str] = mapped_column(Text)
    faceit_match_id: Mapped[str] = mapped_column(Text)


class ChannelDemo(Base):
    __tablename__ = "channel_demos"

    twitch_channel_id: Mapped[str] = mapped_column(Text, primary_key=True)
    token: Mapped[str] = mapped_column(Text)
    expires_at_ms: Mapped[int] = mapped_column(Integer)
