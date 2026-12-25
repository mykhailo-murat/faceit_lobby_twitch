import hmac
import json
import logging
import time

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

logger = logging.getLogger(__name__)

router = APIRouter()
WEBHOOK_PATH = "/api/v1/matches/faceit/webhook"
MAX_NOTIFICATION_BYTES = 1_048_576


def _reject_webhook(request: Request, code: str, retry_after: int | None = None) -> Response:
    request.app.state.match_webhook_rejections[code] += 1
    logger.warning("FACEIT webhook rejected: %s", code)
    return match_error(code, retry_after)


def _invalid_constant(_value: str):
    raise ValueError("Invalid JSON number")


@router.post(WEBHOOK_PATH, status_code=204, response_class=Response,
             operation_id="receiveFaceitNotification")
async def receive_faceit_notification(request: Request) -> Response:
    started = time.monotonic()
    state = request.app.state
    expected = state.match_webhook_token
    if expected is None:
        return _reject_webhook(request, "webhook_unavailable")
    supplied = request.headers.getlist("X-Faceit-Webhook-Token")
    if len(supplied) != 1 or not hmac.compare_digest(supplied[0].encode(), expected.encode()):
        return _reject_webhook(request, "invalid_webhook_token")

    body = bytearray()
    try:
        async for chunk in request.stream():
            if len(body) + len(chunk) > MAX_NOTIFICATION_BYTES:
                return _reject_webhook(request, "notification_too_large")
            body.extend(chunk)
        decoded = json.loads(body.decode("utf-8"), parse_constant=_invalid_constant)
    except (ValueError, UnicodeError, RecursionError, ClientDisconnect):
        return _reject_webhook(request, "invalid_notification_json")
    if not isinstance(decoded, dict):
        return _reject_webhook(request, "invalid_notification_json")
    try:
        event = normalize_notification(decoded)
    except (ValueError, OverflowError):
        return _reject_webhook(request, "invalid_notification")

    retry_after = state.match_webhook_quota.reserve("configured-source")
    if retry_after is not None:
        return _reject_webhook(request, "webhook_rate_limited", retry_after)
    if event is not None:
        if not state.match_store_available or state.match_intake is None:
            return _reject_webhook(request, "webhook_storage_unavailable")
        try:
            if event.terminal_state is not None and state.match_scheduler is not None:
                disposition = await state.match_scheduler.accept_terminal(
                    state.match_intake, event, state.match_clock(),
                )
            else:
                disposition = await database_call(state.match_intake.accept, event, state.match_clock())
        except (MatchWriteFailed, MatchCommitUnknown):
            return _reject_webhook(request, "webhook_storage_unavailable")
        if event.terminal_state is not None:
            logger.info("FACEIT webhook disposition=%s terminal_commit_ms=%.1f",
                        disposition, (time.monotonic() - started) * 1000)
        else:
            logger.info("FACEIT webhook disposition=%s", disposition)
        if state.match_scheduler is not None:
            state.match_scheduler.wake()
    else:
        logger.info("FACEIT webhook disposition=ignored")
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
            state.match_scheduler.pending_result if state.match_scheduler is not None else None,
        )

    try:
        snapshot = await database_call(read_snapshot)
        validated = roster_adapter.validate_python(snapshot)
    except (RosterStorageError, ValidationError):
        return match_error("storage_read_failed")
    return JSONResponse(validated.model_dump(mode="json"), headers={"Cache-Control": "no-store"})
