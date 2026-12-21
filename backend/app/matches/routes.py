import hmac
import json

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.requests import ClientDisconnect

from app.channels.authorization import AuthorizationError
from app.integrations.faceit.notifications import normalize_notification
from app.matches.errors import match_error
from app.matches.intake_repository import MatchCommitUnknown, MatchWriteFailed
from app.matches.roster_service import RosterService, RosterStorageError
from app.matches.scheduler import database_call
from app.matches.schemas import roster_adapter

router = APIRouter()
WEBHOOK_PATH = "/api/v1/matches/faceit/webhook"
MAX_NOTIFICATION_BYTES = 1_048_576


def _invalid_constant(_value: str):
    raise ValueError("Invalid JSON number")


@router.post(WEBHOOK_PATH, status_code=204, response_class=Response,
             operation_id="receiveFaceitNotification")
async def receive_faceit_notification(request: Request) -> Response:
    state = request.app.state
    expected = state.match_webhook_token
    if expected is None:
        return match_error("webhook_unavailable")
    supplied = request.headers.getlist("X-Faceit-Webhook-Token")
    if len(supplied) != 1 or not hmac.compare_digest(supplied[0].encode(), expected.encode()):
        return match_error("invalid_webhook_token")

    body = bytearray()
    try:
        async for chunk in request.stream():
            if len(body) + len(chunk) > MAX_NOTIFICATION_BYTES:
                return match_error("notification_too_large")
            body.extend(chunk)
        decoded = json.loads(body.decode("utf-8"), parse_constant=_invalid_constant)
    except (ValueError, UnicodeError, RecursionError, ClientDisconnect):
        return match_error("invalid_notification_json")
    if not isinstance(decoded, dict):
        return match_error("invalid_notification_json")
    try:
        event = normalize_notification(decoded)
    except (ValueError, OverflowError):
        return match_error("invalid_notification")

    retry_after = state.match_webhook_quota.reserve("configured-source")
    if retry_after is not None:
        return match_error("webhook_rate_limited", retry_after)
    if event is not None:
        if not state.match_store_available or state.match_intake is None:
            return match_error("webhook_storage_unavailable")
        try:
            await database_call(state.match_intake.accept, event, state.match_clock())
        except (MatchWriteFailed, MatchCommitUnknown):
            return match_error("webhook_storage_unavailable")
        if state.match_scheduler is not None:
            state.match_scheduler.wake()
    return Response(status_code=204, headers={"Cache-Control": "no-store"})



@router.get("/api/v1/channels/{channel_id}/match-roster", operation_id="getChannelRoster")
async def get_channel_roster(request: Request, channel_id: str) -> Response:
    state = request.app.state
    verifier = state.roster_authorization
    if verifier is None:
        return match_error("authorization_unavailable")
    supplied = request.headers.getlist("Authorization")
    if len(supplied) != 1:
        return match_error("invalid_token")
    scheme, _, token = supplied[0].partition(" ")
    if scheme.lower() != "bearer" or not token or any(c.isspace() for c in token):
        return match_error("invalid_token")
    try:
        verified_channel = verifier.verify_roster(token, channel_id)
    except AuthorizationError as error:
        return match_error(str(error))
    retry_after = state.roster_quota.reserve(verified_channel)
    if retry_after is not None:
        return match_error("roster_rate_limited", retry_after)
    if not state.match_store_available:
        return match_error("authorization_unavailable")

    def read_snapshot() -> dict:
        return RosterService(state.session_factory).read(
            verified_channel, state.match_clock(), state.match_provider is not None,
        )

    try:
        snapshot = await database_call(read_snapshot)
        validated = roster_adapter.validate_python(snapshot)
    except (RosterStorageError, ValidationError):
        return match_error("storage_read_failed")
    return JSONResponse(validated.model_dump(mode="json"), headers={"Cache-Control": "no-store"})
