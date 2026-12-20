from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class ClosedModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


Nonempty = Annotated[str, Field(min_length=1)]


class FaceitProfile(ClosedModel):
    faceit_player_id: Nonempty
    faceit_nickname: Nonempty
    faceit_profile_url: Annotated[str, Field(
        min_length=1, pattern=r"^https://(?:www\.)?faceit\.com/",
        json_schema_extra={"format": "uri"},
    )]


class ChannelLink(FaceitProfile):
    twitch_channel_id: Nonempty


class LinkedState(ClosedModel):
    link: ChannelLink


class UnconfiguredState(ClosedModel):
    link: None


LinkState = LinkedState | UnconfiguredState


class ProfileLookupRequest(ClosedModel):
    nickname: str


class EligibleProfilePreview(ClosedModel):
    profile: FaceitProfile
    cs2_eligible: Literal[True]
    preview_proof: Nonempty
    preview_expires_at: datetime


class IneligibleProfilePreview(ClosedModel):
    profile: FaceitProfile
    cs2_eligible: Literal[False]


ProfilePreview = Annotated[EligibleProfilePreview | IneligibleProfilePreview,
                           Field(discriminator="cs2_eligible")]


class ConfirmProfileSelectionRequest(ClosedModel):
    faceit_player_id: Nonempty
    preview_proof: Nonempty


class ErrorDetail(ClosedModel):
    code: Nonempty
    message: Nonempty


class ErrorEnvelope(ClosedModel):
    detail: ErrorDetail


class StaleUnlinkDetails(ClosedModel):
    current_link: ChannelLink


class StaleUnlinkDetail(ErrorDetail):
    code: Literal["channel_links.stale_unlink"]
    details: StaleUnlinkDetails


class StaleUnlinkError(ClosedModel):
    detail: StaleUnlinkDetail
