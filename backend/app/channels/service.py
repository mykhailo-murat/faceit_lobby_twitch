from dataclasses import dataclass

from app.channels.rate_limit import VerificationQuota
from app.channels.repository import ChannelLinkRepository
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
        self._quota.reserve(channel_id)
        profile = await self._provider.lookup(nickname)
        proof = self._proofs.issue(channel_id, profile.player_id) if profile.cs2_eligible else None
        return ProfilePreview(profile, proof)
