from sqlalchemy import Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class ChannelLink(Base):
    __tablename__ = "channel_links"

    twitch_channel_id: Mapped[str] = mapped_column(Text, primary_key=True, nullable=False)
    faceit_player_id: Mapped[str] = mapped_column(Text, nullable=False)
    faceit_nickname: Mapped[str] = mapped_column(Text, nullable=False)
    faceit_profile_url: Mapped[str] = mapped_column(Text, nullable=False)
