from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    TypeAdapter,
    ValidationError,
    field_validator,
    model_validator,
)

Text = Annotated[str, Field(min_length=1, pattern=r"\S")]
Count = Annotated[int, Field(ge=0)]
Position = Literal[1, 2]


class Closed(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Context(Closed):
    link_token: Text
    faceit_match_id: Annotated[Text, Field(max_length=256)]
    generation: Count


class Team(Closed):
    team_position: Position
    team_name: Text | None


class Absent(Closed):
    state: Literal["absent"]


class Loading(Context):
    state: Literal["loading"]


class Published(Context):
    state: Literal["published"]
    teams: Annotated[list[Team], Field(min_length=2, max_length=2)]

    @model_validator(mode="after")
    def ordered(self):
        if [t.team_position for t in self.teams] != [1, 2]:
            raise ValueError("Invalid team positions")
        return self


class DemoPublished(Published):
    demo_expires_at_ms: Annotated[int, Field(gt=0)]


class DemoStatus(Closed):
    expires_at_ms: Count | None


class Metric(Closed):
    value: float | None
    count: Count | None

    @model_validator(mode="after")
    def sample(self):
        if bool(self.count) != (self.value is not None):
            raise ValueError("Invalid sample")
        return self


class RecentMetric(Metric):
    count: Annotated[int, Field(ge=0, le=30)] | None


class Wins(RecentMetric):
    value: Annotated[float, Field(ge=0, le=100)] | None


class Metrics(Closed):
    wins: Wins
    rating: RecentMetric
    swing: RecentMetric
    kills: RecentMetric
    deaths: RecentMetric
    assists: RecentMetric
    kd: RecentMetric
    kr: RecentMetric
    adr: RecentMetric


class MapStats(Closed):
    map_id: Text
    short_name: Text
    matches: Count | None
    rating: Metric

    @model_validator(mode="after")
    def coverage(self):
        if self.matches is not None and (self.rating.count or 0) > self.matches:
            raise ValueError("Invalid map count")
        return self


class Lifetime(Closed):
    cs2: Count | None
    csgo: Count | None


def avatar_url(value):
    if isinstance(value, str) and value.startswith("https://"):
        try:
            return str(HttpUrl(value))
        except ValidationError:
            return None
    return None


class Card(Closed):
    faceit_player_id: Text
    nickname: Text
    avatar_url: HttpUrl | None
    country: Text | None
    elo: Count | None
    skill_level: Count | None
    recent: Annotated[list[Literal["W", "L", "D"] | None], Field(max_length=5)]
    metrics: Metrics
    maps: Annotated[list[MapStats], Field(min_length=1)]
    lifetime: Lifetime

    @field_validator("avatar_url", mode="before")
    @classmethod
    def validate_avatar(cls, value):
        return avatar_url(value)


class SelectedTeam(Context):
    team_position: Position
    gameplay_started_at: Annotated[int, Field(gt=0)]
    linked_faceit_player_id: Text | None
    players: Annotated[list[Card], Field(min_length=5, max_length=5)]

    @model_validator(mode="after")
    def membership(self):
        ids = {card.faceit_player_id for card in self.players}
        if len(ids) != 5 or (self.linked_faceit_player_id and self.linked_faceit_player_id not in ids):
            raise ValueError("Invalid membership")
        pool = [m.map_id for m in self.players[0].maps]
        if len(set(pool)) != len(pool) or any([m.map_id for m in p.maps] != pool for p in self.players):
            raise ValueError("Invalid pool")
        return self


publication = TypeAdapter(Absent | Loading | Published | DemoPublished)
team = TypeAdapter(SelectedTeam)
