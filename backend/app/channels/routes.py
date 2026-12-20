from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Path, Query, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.channels.authorization import AuthorizationError
from app.channels.errors import ERRORS, error_response
from app.channels.repository import AmbiguousWriteError, SavedProfile
from app.channels.schemas import (
    ConfirmProfileSelectionRequest,
    ErrorEnvelope,
    LinkedState,
    LinkState,
    ProfileLookupRequest,
    ProfilePreview,
    StaleUnlinkError,
    UnconfiguredState,
)
from app.channels.service import ChannelServiceError
from app.integrations.faceit.client import VerifiedProfile, normalize_profile_url

ROUTE = "/api/v1/channels/{channel_id}/faceit-link"
router = APIRouter(prefix=ROUTE)
bearer = HTTPBearer(scheme_name="BearerAuth", bearerFormat="JWT", auto_error=False)


def owner_channel(request: Request, channel_id: Annotated[str, Path(min_length=1)],
                  authorization: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    verifier = request.app.state.channel_authorization
    if verifier is None or authorization is None:
        raise AuthorizationError("invalid_token")
    token = authorization.credentials
    if not token or " " in token:
        raise AuthorizationError("invalid_token")
    return verifier.verify(token, channel_id)


OwnerChannel = Annotated[str, Depends(owner_channel)]


def public_profile(profile: SavedProfile | VerifiedProfile) -> dict[str, str]:
    return {"faceit_player_id": profile.player_id, "faceit_nickname": profile.nickname,
            "faceit_profile_url": normalize_profile_url(profile.profile_url)}


def link_state(channel_id: str, profile: SavedProfile | None) -> dict:
    if profile is None:
        return {"link": None}
    return {"link": {"twitch_channel_id": channel_id, **public_profile(profile)}}


def contract_responses(*codes: str) -> dict:
    no_store = {"Cache-Control": {"schema": {"type": "string", "const": "no-store"}}}
    responses: dict = {200: {"headers": no_store}}
    by_status: dict[int, list[str]] = {}
    for code in ("invalid_token", "access_denied", *codes):
        status, _ = ERRORS[code]
        by_status.setdefault(status, []).append("channel_links." + code)
    for status, names in by_status.items():
        headers = dict(no_store)
        if status == 401:
            headers["WWW-Authenticate"] = {"schema": {"type": "string", "example": "Bearer"}}
        elif status == 429:
            headers["Retry-After"] = {"schema": {"type": "integer", "minimum": 0}}
        stale = names == ["channel_links.stale_unlink"]
        responses[status] = {
            "model": StaleUnlinkError if stale else ErrorEnvelope,
            "headers": headers,
            "content": {"application/json": {"schema": {
                "properties": {"detail": {"properties": {"code": {"enum": names}}}},
            }}},
        }
    return responses


provider_errors = (
    "profile_not_found", "rate_limit_exceeded", "provider_rate_limited",
    "provider_invalid_response", "provider_unavailable", "provider_timeout",
)


@router.get("", operation_id="getChannelLink", response_model=LinkState,
            responses=contract_responses("storage_read_failed"))
async def get_channel_link(request: Request, response: Response, owner: OwnerChannel):
    profile = await request.app.state.channel_service.read(owner)
    response.headers["Cache-Control"] = "no-store"
    try:
        return link_state(owner, profile)
    except ValueError:
        raise ChannelServiceError("storage_read_failed") from None


@router.post("/preview", operation_id="previewFaceitProfile", response_model=ProfilePreview,
             responses=contract_responses("invalid_request", "invalid_nickname", *provider_errors))
async def preview_profile(body: ProfileLookupRequest, request: Request, response: Response, owner: OwnerChannel):
    preview = await request.app.state.channel_service.preview(owner, body.nickname)
    result = {"profile": public_profile(preview.profile), "cs2_eligible": preview.profile.cs2_eligible}
    if preview.proof is not None:
        result["preview_proof"] = preview.proof.token
        result["preview_expires_at"] = preview.proof.expires_at
    response.headers["Cache-Control"] = "no-store"
    return result


@router.put("", operation_id="confirmChannelLink", response_model=LinkedState,
            responses=contract_responses("invalid_request", "invalid_preview", "preview_expired",
                                         "cs2_required", "storage_write_failed", "player_id_mismatch",
                                         *provider_errors))
async def confirm_link(body: ConfirmProfileSelectionRequest, request: Request, response: Response, owner: OwnerChannel):
    profile = await request.app.state.channel_service.confirm(owner, body.faceit_player_id, body.preview_proof)
    response.headers["Cache-Control"] = "no-store"
    return link_state(owner, profile)


@router.delete("", operation_id="unlinkChannelLink", response_model=UnconfiguredState,
               responses=contract_responses("invalid_request", "storage_write_failed", "stale_unlink"))
async def unlink_profile(request: Request, response: Response, owner: OwnerChannel,
                         expected_player_id: Annotated[str, Query(min_length=1)]):
    current = await request.app.state.channel_service.unlink(owner, expected_player_id)
    if current is not None:
        try:
            return error_response("stale_unlink", details={"current_link": link_state(owner, current)["link"]})
        except ValueError:
            raise AmbiguousWriteError() from None
    response.headers["Cache-Control"] = "no-store"
    return {"link": None}


def publish_channel_contract(app: FastAPI) -> None:
    generate = app.openapi

    def openapi() -> dict:
        schema = generate()
        # The read has no request body or query parameters, and its nonempty path is
        # required by routing. It has no contracted framework validation response.
        schema["paths"][ROUTE]["get"]["responses"].pop("422", None)
        return schema

    app.openapi = openapi
