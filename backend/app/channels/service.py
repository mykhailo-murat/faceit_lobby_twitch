import asyncio
from dataclasses import dataclass

from sqlalchemy.exc import SQLAlchemyError

from app.channels.rate_limit import VerificationQuota
from app.channels.repository import (
    ChannelLinkRepository,
    ConfirmedWriteError,
    SavedProfile,
)
from app.channels.selection import PreviewProof, PreviewProofs
from app.integrations.faceit.client import FaceitClient, VerifiedProfile


class ChannelServiceError(Exception):
    """A channel configuration operation was rejected or failed."""


@dataclass(frozen=True)
class ProfilePreview:
    profile: VerifiedProfile
    proof: PreviewProof | None


class ChannelLinkService:
    def __init__(self, provider: FaceitClient, proofs: PreviewProofs, quota: VerificationQuota,
                 repository: ChannelLinkRepository) -> None:
        self._provider = provider
        self._proofs = proofs
        self._quota = quota
        self._repository = repository

    async def preview(self, channel_id: str, nickname: str) -> ProfilePreview:
        nickname = nickname.strip()
        if not nickname:
            raise ChannelServiceError("invalid_nickname")
        try:
            nickname.encode("utf-8")
        except UnicodeError:
            raise ChannelServiceError("invalid_nickname") from None
        self._quota.reserve(channel_id)
        profile = await self._provider.lookup(nickname)
        proof = self._proofs.issue(channel_id, profile.player_id) if profile.cs2_eligible else None
        return ProfilePreview(profile, proof)


    async def confirm(self, channel_id: str, player_id: str, proof: str) -> SavedProfile:
        self._proofs.verify(proof, channel_id, player_id)
        self._quota.reserve(channel_id)
        profile = await self._provider.revalidate(player_id)
        if profile.player_id != player_id:
            raise ChannelServiceError("player_id_mismatch")
        if not profile.cs2_eligible:
            raise ChannelServiceError("cs2_required")
        saved = SavedProfile(profile.player_id, profile.nickname, profile.profile_url)
        try:
            return await asyncio.to_thread(self._repository.save, channel_id, saved)
        except ConfirmedWriteError:
            raise ChannelServiceError("storage_write_failed") from None


    async def read(self, channel_id: str) -> SavedProfile | None:
        try:
            return await asyncio.to_thread(self._repository.get, channel_id)
        except SQLAlchemyError:
            raise ChannelServiceError("storage_read_failed") from None

    async def unlink(self, channel_id: str, expected_player_id: str) -> SavedProfile | None:
        try:
            return await asyncio.to_thread(self._repository.unlink, channel_id, expected_player_id)
        except ConfirmedWriteError:
            raise ChannelServiceError("storage_write_failed") from None
