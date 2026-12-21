from fastapi.responses import JSONResponse

ERRORS = {
    "invalid_token": (401, "A current signed Twitch extension authorization token is required."),
    "access_denied": (403, "The caller is not authorized to read the roster for this channel."),
    "roster_rate_limited": (429, "Roster read limit reached. Retry after the indicated interval."),
    "storage_read_failed": (500, "Could not load the current roster state. Try again."),
    "authorization_unavailable": (503, "Roster authorization is temporarily unavailable."),
    "invalid_webhook_token": (401, "Valid FACEIT webhook authentication is required."),
    "invalid_notification_json": (400, "Expected a valid JSON object."),
    "notification_too_large": (413, "Notification body exceeds the allowed limit."),
    "invalid_notification": (422, "Invalid FACEIT lifecycle notification."),
    "webhook_rate_limited": (429, "Webhook admission limit reached. Retry after the indicated interval."),
    "webhook_unavailable": (503, "Lifecycle notification intake is temporarily unavailable."),
    "webhook_storage_unavailable": (503, "Notification disposition could not be confirmed. Retry if delivery is supported."),
}


def match_error(code: str, retry_after: int | None = None) -> JSONResponse:
    status, message = ERRORS[code]
    headers = {"Cache-Control": "no-store"}
    if code == "invalid_token":
        headers["WWW-Authenticate"] = "Bearer"
    if retry_after is not None:
        headers["Retry-After"] = str(retry_after)
    return JSONResponse({"detail": {"code": "matches." + code, "message": message}},
                        status_code=status, headers=headers)
