from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from app.channels.authorization import AuthorizationError
from app.channels.errors import error_response
from app.channels.repository import SavedProfile
from app.integrations.faceit.client import VerifiedProfile

router = APIRouter(prefix="/api/v1/channels/{channel_id}/faceit-link")


class LookupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    nickname: str


def owner_channel(request: Request, channel_id: str,
                  authorization: Annotated[str | None, Header()] = None) -> str:
    verifier = request.app.state.channel_authorization
    if verifier is None or not authorization:
        raise AuthorizationError("invalid_token")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token or " " in token:
        raise AuthorizationError("invalid_token")
    return verifier.verify(token, channel_id)


OwnerChannel = Annotated[str, Depends(owner_channel)]


def public_profile(profile: SavedProfile | VerifiedProfile) -> dict[str, str]:
    return {"faceit_player_id": profile.player_id, "faceit_nickname": profile.nickname,
            "faceit_profile_url": profile.profile_url}


def link_state(channel_id: str, profile: SavedProfile | None) -> dict:
    if profile is None:
        return {"link": None}
    return {"link": {"twitch_channel_id": channel_id, **public_profile(profile)}}


@router.get("")
async def get_channel_link(request: Request, response: Response, owner: OwnerChannel):
    profile = await request.app.state.channel_service.read(owner)
    response.headers["Cache-Control"] = "no-store"
    return link_state(owner, profile)


@router.post("/preview")
async def preview_profile(body: LookupRequest, request: Request, response: Response, owner: OwnerChannel):
    preview = await request.app.state.channel_service.preview(owner, body.nickname)
    result = {"profile": public_profile(preview.profile), "cs2_eligible": preview.profile.cs2_eligible}
    if preview.proof is not None:
        result["preview_proof"] = preview.proof.token
        result["preview_expires_at"] = preview.proof.expires_at.isoformat().replace("+00:00", "Z")
    response.headers["Cache-Control"] = "no-store"
    return result


class ConfirmRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    faceit_player_id: str = Field(min_length=1)
    preview_proof: str = Field(min_length=1)


@router.put("")
async def confirm_link(body: ConfirmRequest, request: Request, response: Response, owner: OwnerChannel):
    profile = await request.app.state.channel_service.confirm(owner, body.faceit_player_id, body.preview_proof)
    response.headers["Cache-Control"] = "no-store"
    return link_state(owner, profile)


@router.delete("")
async def unlink_profile(request: Request, response: Response, owner: OwnerChannel,
                         expected_player_id: Annotated[str, Query(min_length=1)]):
    current = await request.app.state.channel_service.unlink(owner, expected_player_id)
    if current is not None:
        return error_response("stale_unlink", details={"current_link": link_state(owner, current)["link"]})
    response.headers["Cache-Control"] = "no-store"
    return {"link": None}
