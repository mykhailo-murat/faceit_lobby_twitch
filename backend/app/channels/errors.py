from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.channels.authorization import AuthorizationError
from app.channels.rate_limit import RateLimitExceeded
from app.channels.repository import AmbiguousWriteError
from app.channels.selection import SelectionError
from app.channels.service import ChannelServiceError
from app.integrations.faceit.client import ProviderError

ERRORS = {
    "invalid_token": (401, "A current signed Twitch extension authorization token is required."),
    "access_denied": (403, "The caller lacks broadcaster authority for the requested channel."),
    "invalid_request": (422, "The request body or parameter is missing or has an invalid type or shape."),
    "invalid_nickname": (400, "Enter a valid nonempty FACEIT nickname."),
    "profile_not_found": (404, "This FACEIT profile could not be found. Search again."),
    "invalid_preview": (400, "Search again to select a current profile."),
    "preview_expired": (409, "Search again to select a current profile."),
    "cs2_required": (409, "The selected FACEIT profile requires a linked CS2 account."),
    "rate_limit_exceeded": (429, "Channel lookup limit reached. Try again after the indicated interval."),
    "provider_rate_limited": (429, "FACEIT lookup limit reached. Try again later."),
    "provider_invalid_response": (502, "FACEIT returned an invalid response. Try again."),
    "player_id_mismatch": (502, "FACEIT returned a different player identity. Search again."),
    "provider_unavailable": (503, "FACEIT is temporarily unavailable. Try again."),
    "provider_timeout": (504, "FACEIT check timed out. Try again."),
    "storage_read_failed": (500, "Could not load channel configuration. Try again."),
    "storage_write_failed": (500, "Could not save channel configuration. Try again."),
    "stale_unlink": (409, "The channel profile changed. Confirm removal of the current profile."),
}


def error_response(code: str, retry_after: int | None = None,
                   details: dict | None = None) -> JSONResponse:
    status, message = ERRORS[code]
    headers = {"Cache-Control": "no-store"}
    if status == 401:
        headers["WWW-Authenticate"] = "Bearer"
    if status == 429 and retry_after is not None:
        headers["Retry-After"] = str(retry_after)
    detail = {"code": "channel_links." + code, "message": message}
    if details is not None:
        detail["details"] = details
    return JSONResponse({"detail": detail}, status_code=status, headers=headers)


def register_channel_errors(app: FastAPI) -> None:
    async def domain_error(_request: Request, exc: Exception) -> JSONResponse:
        return error_response(str(exc), getattr(exc, "retry_after", None))

    for error in (AuthorizationError, RateLimitExceeded, SelectionError, ChannelServiceError, ProviderError):
        app.add_exception_handler(error, domain_error)

    @app.exception_handler(AmbiguousWriteError)
    async def ambiguous_write(_request: Request, _exc: AmbiguousWriteError) -> JSONResponse:
        # Do not send the contracted confirmed-rollback code for an unconfirmed result.
        return JSONResponse(
            {"detail": "The channel mutation result is unknown."},
            status_code=500, headers={"Cache-Control": "no-store"},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        if (request.url.path.startswith("/api/v1/channels/")
                and not request.url.path.endswith("/match-roster")):
            return error_response("invalid_request")
        return await request_validation_exception_handler(request, exc)
