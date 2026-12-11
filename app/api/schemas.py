"""Modelos Pydantic que validam as entradas e saídas da API."""

from typing import Literal

from pydantic import BaseModel, Field

NarrationStyle = Literal["formal", "humoristico", "tecnico"]


# ---------- Entradas ----------

class MatchRequest(BaseModel):
    match_id: int = Field(..., gt=0, examples=[266424], description="ID da partida no StatsBomb")


class PlayerProfileRequest(MatchRequest):
    player_name: str = Field(..., min_length=2, examples=["Neymar"],
                             description="Nome ou apelido do jogador (parcial, sem acento)")


class NarrationRequest(MatchRequest):
    style: NarrationStyle = Field("formal", description="formal, humoristico ou tecnico")


# ---------- Saídas ----------

class Goal(BaseModel):
    minute: int
    period: int
    team: str
    player: str
    assist: str | None
    type: str | None
    own_goal: bool


class Card(BaseModel):
    minute: int
    period: int
    team: str
    player: str
    card: str


class MatchSummaryResponse(BaseModel):
    match_id: int
    home_team: str
    away_team: str
    score: dict[str, int]
    penalty_shootout: dict[str, int] | None
    goals: list[Goal]
    cards: list[Card]
    summary: str


class PlayerStats(BaseModel):
    passes: int
    passes_completed: int
    pass_accuracy: float
    key_passes: int
    assists: int
    shots: int
    shots_on_target: int
    goals: int
    xg: float
    tackles: int
    interceptions: int
    dribbles: int
    fouls_committed: int


class PlayerProfileResponse(BaseModel):
    match_id: int
    name: str
    nickname: str | None
    team: str
    jersey_number: int
    minutes_played: int
    stats: PlayerStats


class PlayerListItem(BaseModel):
    name: str
    nickname: str | None
    team: str
    jersey_number: int
    played: bool


class NarrationResponse(BaseModel):
    match_id: int
    style: NarrationStyle
    narration: str


# ---------- Eventos, comparação e agente ----------

from app.agent.tools import EVENT_TYPES as _EVENT_TYPES  # noqa: E402

EventType = Literal[tuple(_EVENT_TYPES)]
Period = Literal[1, 2, 3, 4]


class EventsRequest(MatchRequest):
    event_type: EventType | None = Field(None, examples=["gol"], description="gol, cartao, finalizacao, passe...")
    team: str | None = Field(None, examples=["Barcelona"])
    player_name: str | None = Field(None, examples=["Neymar"])
    period: Period | None = Field(None, description="1 = 1º tempo, 2 = 2º tempo, 3/4 = prorrogação")
    limit: int = Field(50, ge=1, le=1000)


class EventItem(BaseModel):
    minuto: int
    tempo: int
    time: str
    jogador: str | None
    tipo: str
    detalhe: str | None


class EventsResponse(BaseModel):
    match_id: int
    total: int
    events: list[EventItem]


class CompareRequest(MatchRequest):
    player_a: str = Field(..., min_length=2, examples=["Neymar"])
    player_b: str = Field(..., min_length=2, examples=["Suárez"])
    period: Period | None = None


class CompareResponse(BaseModel):
    match_id: int
    players: dict[str, dict[str, float | int | str]]


class AskRequest(MatchRequest):
    question: str = Field(..., min_length=3, examples=["Quem deu mais passes na partida?"])


class AgentStep(BaseModel):
    tool: str
    args: dict
    result: str


class AskResponse(BaseModel):
    match_id: int
    question: str
    answer: str
    steps: list[AgentStep]
