from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.channels.authorization import AuthorizationError
from app.channels.routes import OwnerChannel
from app.matches.errors import ERRORS
from app.matches.intake_repository import MatchCommitUnknown, MatchWriteFailed
from app.matches.scheduler import database_call
from app.statistics.demo import configure
from app.statistics.read import read
from app.statistics.schemas import DemoStatus, publication, team

router = APIRouter()
PATH = "/api/v1/channels/{channel_id}/historical-team-stats"


def error(code, retry=None):
    status, message = ERRORS[code]
    headers = {"Cache-Control": "no-store"}
    if code == "invalid_token":
        headers["WWW-Authenticate"] = "Bearer"
    if retry is not None:
        headers["Retry-After"] = str(retry)
    return JSONResponse({"code": "matches." + code, "message": message}, status, headers)


def selection(request, position):
    query = request.query_params
    if (position not in ("1", "2") or len(query.multi_items()) != 3
            or set(query) != {"link_token", "faceit_match_id", "generation"}):
        return None
    value = query["generation"]
    if not value.isascii() or not value.isdecimal() or len(value) > 19:
        return None
    return int(position), {**dict(query), "generation": int(value)}


async def respond(request, channel, position=None):
    state = request.app.state
    verifier = state.roster_authorization
    if not verifier or not state.stats_available:
        return error("authorization_unavailable")
    values = request.headers.getlist("Authorization")
    if len(values) != 1:
        return error("invalid_token")
    scheme, _, token = values[0].partition(" ")
    if scheme.lower() != "bearer" or not token or any(c.isspace() for c in token):
        return error("invalid_token")
    try:
        channel = verifier.verify_roster(token, channel)
    except AuthorizationError as exc:
        return error(str(exc))
    retry = state.stats_quota.reserve(channel)
    if retry is not None:
        return error("roster_rate_limited", retry)
    selected = selection(request, position) if position is not None else None
    if position is not None and selected is None:
        return error("access_denied")
    try:
        data = await database_call(read, state.session_factory, channel, selected, state.match_clock())
        if data is None:
            return error("access_denied")
        model = (team if selected else publication).validate_python(data)
        return JSONResponse(model.model_dump(mode="json"), headers={"Cache-Control": "no-store"})
    except (SQLAlchemyError, ValueError, TypeError, KeyError, ValidationError):
        return error("storage_read_failed")


@router.get(PATH, operation_id="getChannelStatsPublication")
async def publication_read(request: Request, channel_id: str):
    return await respond(request, channel_id)


@router.get(PATH + "/teams/{team_position}", operation_id="getChannelTeamStats")
async def team_read(request: Request, channel_id: str, team_position: str):
    return await respond(request, channel_id, team_position)


@router.get(PATH + "/demo", response_model=DemoStatus, operation_id="getChannelDemo")
@router.put(PATH + "/demo", response_model=DemoStatus, operation_id="startChannelDemo")
@router.delete(PATH + "/demo", response_model=DemoStatus, operation_id="endChannelDemo")
async def channel_demo(request: Request, owner: OwnerChannel):
    state = request.app.state
    if not state.demo_available:
        return error("authorization_unavailable")
    try:
        data = await database_call(configure, state.session_factory, owner, request.method, state.match_clock())
    except (SQLAlchemyError, MatchWriteFailed, MatchCommitUnknown):
        return error("storage_read_failed")
    return JSONResponse(data, headers={"Cache-Control": "no-store"})


def publish_stats_contract(app):
    generate = app.openapi

    def openapi():
        schema = generate()
        models = schema["components"]["schemas"]
        for path, adapter in ((PATH, publication), (PATH + "/teams/{team_position}", team)):
            operation = schema["paths"][path]["get"]
            operation["security"] = [{"BearerAuth": []}]
            if adapter is team:
                operation["parameters"][1]["schema"] = {"type": "integer", "enum": [1, 2]}
                operation["parameters"].extend(
                    {"name": name, "in": "query", "required": True, "schema": kind}
                    for name, kind in (("link_token", {"type": "string", "minLength": 1}),
                                       ("faceit_match_id", {"type": "string", "minLength": 1, "maxLength": 256}),
                                       ("generation", {"type": "integer", "minimum": 0}))
                )
            body = adapter.json_schema(ref_template="#/components/schemas/{model}")
            models.update(body.pop("$defs", {}))
            responses = {"200": {"description": "Authorized statistics",
                                 "content": {"application/json": {"schema": body}}}}
            for code in ("invalid_token", "access_denied", "roster_rate_limited",
                         "storage_read_failed", "authorization_unavailable"):
                status, message = ERRORS[code]
                responses[str(status)] = {"description": message, "content": {"application/json": {"schema": {
                    "type": "object", "additionalProperties": False, "required": ["code", "message"],
                    "properties": {"code": {"const": "matches." + code}, "message": {"type": "string"}},
                }}}}
            for response in responses.values():
                response["headers"] = {"Cache-Control": {"schema": {"type": "string", "const": "no-store"}}}
            responses["401"]["headers"]["WWW-Authenticate"] = {"schema": {"const": "Bearer"}}
            responses["429"]["headers"]["Retry-After"] = {"schema": {"type": "integer", "minimum": 1}}
            operation["responses"] = responses
        return schema

    app.openapi = openapi
