"""Closed match response models and the published callback/read contract."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

from app.integrations.faceit.notifications import SUPPORTED_EVENTS
from app.matches.errors import ERRORS


class ClosedModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


Nonblank = Annotated[str, Field(min_length=1, pattern=r"\S")]
MatchId = Annotated[str, Field(min_length=1, max_length=256, pattern=r"\S")]


class RosterPlayer(ClosedModel):
    faceit_player_id: Nonblank
    nickname: Nonblank


class RosterTeam(ClosedModel):
    team_position: Literal[1, 2]
    team_name: Nonblank | None
    players: Annotated[list[RosterPlayer], Field(min_length=5, max_length=5)]


class MatchRoster(ClosedModel):
    faceit_match_id: MatchId
    linked_faceit_player_id: Nonblank
    teams: Annotated[list[RosterTeam], Field(min_length=2, max_length=2)]

    @model_validator(mode="after")
    def complete_ordered_membership(self):
        if [team.team_position for team in self.teams] != [1, 2]:
            raise ValueError("Invalid source team order")
        ids = [player.faceit_player_id for team in self.teams for player in team.players]
        if len(set(ids)) != 10 or self.linked_faceit_player_id not in ids:
            raise ValueError("Invalid player membership")
        return self


class AvailableRosterState(ClosedModel):
    state: Literal["available"]
    roster: MatchRoster
    grace_remaining_ms: None


class GraceRosterState(ClosedModel):
    state: Literal["temporarily_unavailable"]
    roster: MatchRoster
    grace_remaining_ms: Annotated[int, Field(ge=1, le=60000)]
    grace_started_at_ms: Annotated[int, Field(ge=0, le=9007199254740991)]


class HiddenRosterState(ClosedModel):
    state: Literal["unconfigured", "no_match", "preparing", "invalid_roster", "temporarily_unavailable"]
    roster: None
    grace_remaining_ms: None


ChannelRosterState = AvailableRosterState | GraceRosterState | HiddenRosterState
roster_adapter = TypeAdapter(ChannelRosterState)


class MatchErrorDetail(ClosedModel):
    code: str
    message: Nonblank


class MatchError(ClosedModel):
    detail: MatchErrorDetail


def _ref(name: str) -> dict:
    return {"$ref": "#/components/schemas/" + name}


def _callback_schema() -> dict:
    event = {"type": "string", "enum": list(SUPPORTED_EVENTS)}
    metadata = {"type": "string", "minLength": 1, "pattern": r"\S"}
    payload = {
        "type": "object", "required": ["id"], "additionalProperties": True,
        "properties": {"id": {"type": "string", "minLength": 1, "maxLength": 256, "pattern": r"\S"},
                       "teams": {}},
    }
    return {
        "LifecycleEvent": event,
        "MatchEventPayload": payload,
        "FaceitLifecycleNotification": {
            "type": "object", "required": ["event", "payload"], "additionalProperties": True,
            "properties": {
                "event": _ref("LifecycleEvent"), "payload": _ref("MatchEventPayload"),
                "event_id": metadata, "transaction_id": metadata,
                "timestamp": {"type": "string", "format": "date-time"},
                "version": {"type": "integer", "minimum": 0},
                "retry_count": {"type": "integer", "minimum": 0},
            },
        },
        "IgnoredFaceitNotification": {
            "type": "object", "required": ["event"], "additionalProperties": True,
            "properties": {"event": {**metadata, "not": {"enum": list(SUPPORTED_EVENTS)}}},
        },
        "FaceitNotification": {"oneOf": [
            _ref("FaceitLifecycleNotification"), _ref("IgnoredFaceitNotification"),
        ]},
    }


def _responses(codes: tuple[str, ...], success: int) -> dict:
    no_store = {"Cache-Control": {"schema": {"type": "string", "const": "no-store"}}}
    responses = {str(success): {"description": "Success", "headers": no_store}}
    if success == 200:
        responses["200"]["content"] = {"application/json": {"schema": _ref("ChannelRosterState")}}
    for code in codes:
        status, message = ERRORS[code]
        entry = responses.setdefault(str(status), {
            "description": message, "headers": dict(no_store),
            "content": {"application/json": {"schema": {"allOf": [
                _ref("MatchError"), {"type": "object", "properties": {
                    "detail": {"type": "object", "properties": {"code": {"enum": []}}},
                }},
            ]}}},
        })
        entry["content"]["application/json"]["schema"]["allOf"][1]["properties"]["detail"]["properties"]["code"]["enum"].append(
            "matches." + code,
        )
        if code == "invalid_token":
            entry["headers"]["WWW-Authenticate"] = {"schema": {"type": "string", "const": "Bearer"}}
        if status == 429:
            entry["headers"]["Retry-After"] = {"schema": {"type": "integer", "minimum": 1}}
    return responses


def publish_match_contract(app) -> None:
    generate = app.openapi

    def openapi() -> dict:
        schema = generate()
        components = schema["components"]
        models = components.setdefault("schemas", {})
        generated = roster_adapter.json_schema(ref_template="#/components/schemas/{model}")
        models.update(generated.pop("$defs"))
        models["ChannelRosterState"] = {"oneOf": generated["anyOf"]}
        models["RosterTeam"]["properties"]["players"]["uniqueItems"] = True
        for name, position in (("FirstRosterTeam", 1), ("SecondRosterTeam", 2)):
            models[name] = {"allOf": [_ref("RosterTeam"), {"type": "object", "properties": {
                "team_position": {"type": "integer", "const": position},
            }}]}
        models["MatchRoster"]["properties"]["teams"].update({
            "prefixItems": [_ref("FirstRosterTeam"), _ref("SecondRosterTeam")],
            "items": False,
        })
        error = MatchError.model_json_schema(ref_template="#/components/schemas/{model}")
        models.update(error.pop("$defs"))
        models["MatchError"] = error
        models["MatchErrorDetail"]["properties"]["code"]["enum"] = ["matches." + code for code in ERRORS]
        models.update(_callback_schema())
        components["securitySchemes"]["FaceitWebhookToken"] = {
            "type": "apiKey", "in": "header", "name": "X-Faceit-Webhook-Token",
        }
        get = schema["paths"]["/api/v1/channels/{channel_id}/match-roster"]["get"]
        get["security"] = [{"BearerAuth": []}]
        get["responses"] = _responses((
            "invalid_token", "access_denied", "roster_rate_limited",
            "storage_read_failed", "authorization_unavailable",
        ), 200)
        post = schema["paths"]["/api/v1/matches/faceit/webhook"]["post"]
        post["security"] = [{"FaceitWebhookToken": []}]
        post["requestBody"] = {"required": True, "content": {
            "application/json": {"schema": _ref("FaceitNotification")},
        }}
        post["x-max-body-bytes"] = 1048576
        post["responses"] = _responses((
            "invalid_notification_json", "invalid_webhook_token", "notification_too_large",
            "invalid_notification", "webhook_rate_limited", "webhook_unavailable",
            "webhook_storage_unavailable",
        ), 204)
        return schema

    app.openapi = openapi
