"""API FastAPI: sumarização, perfil de jogador e narração de partidas.

Para rodar:  uvicorn app.api.main:app --reload
Documentação interativa: http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI, HTTPException, Query

from app.agent.agent import ask, build_agent
from app.agent.tools import compare_players, query_events
from app.api.schemas import (
    AskRequest,
    AskResponse,
    CompareRequest,
    CompareResponse,
    EventsRequest,
    EventsResponse,
    MatchRequest,
    MatchSummaryResponse,
    NarrationRequest,
    NarrationResponse,
    PlayerListItem,
    PlayerProfileRequest,
    PlayerProfileResponse,
)
from app.core.events import extract_key_events
from app.core.player_stats import get_player_profile, list_players
from app.core.statsbomb_client import MatchNotFoundError, get_match_data
from app.llm.client import LLMConfigError
from app.llm.narrator import narrate_match
from app.llm.summarizer import summarize_match

app = FastAPI(
    title="Futebol Analytics API",
    description="Análise de partidas com dados abertos do StatsBomb e LLM (Groq).",
    version="1.0.0",
)


def _load_match(match_id: int) -> dict:
    try:
        return get_match_data(match_id)
    except MatchNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))


def _run_llm(function, *args):
    try:
        return function(*args)
    except LLMConfigError as error:
        raise HTTPException(status_code=503, detail=str(error))
    except Exception as error:  # falha na chamada à Groq (limite de uso, rede etc.)
        raise HTTPException(status_code=502, detail=f"Erro ao chamar o LLM: {error}")


@app.get("/", tags=["status"])
def root():
    return {"status": "ok", "docs": "/docs"}


@app.post("/match_summary", response_model=MatchSummaryResponse, tags=["partida"])
def match_summary(request: MatchRequest):
    """Retorna os eventos principais e um resumo em texto gerado pelo LLM."""
    match_data = _load_match(request.match_id)
    key = extract_key_events(match_data["events"])
    home, away = key["teams"]
    return MatchSummaryResponse(
        match_id=request.match_id,
        home_team=home,
        away_team=away,
        score=key["score"],
        penalty_shootout=key["penalty_shootout"],
        goals=key["goals"],
        cards=key["cards"],
        summary=_run_llm(summarize_match, match_data),
    )


@app.post("/player_profile", response_model=PlayerProfileResponse, tags=["jogador"])
def player_profile(request: PlayerProfileRequest):
    """Retorna o perfil detalhado de um jogador da partida."""
    match_data = _load_match(request.match_id)
    profile = get_player_profile(match_data, request.player_name)
    if profile is None:
        raise HTTPException(status_code=404,
                            detail=f"Jogador '{request.player_name}' não encontrado na partida {request.match_id}.")
    return PlayerProfileResponse(match_id=request.match_id, **profile)


@app.post("/narration", response_model=NarrationResponse, tags=["partida"])
def narration(request: NarrationRequest):
    """Gera a narração da partida no estilo escolhido (formal, humoristico ou tecnico)."""
    match_data = _load_match(request.match_id)
    text = _run_llm(narrate_match, match_data, request.style)
    return NarrationResponse(match_id=request.match_id, style=request.style, narration=text)


@app.get("/players", response_model=list[PlayerListItem], tags=["jogador"])
def players(match_id: int = Query(..., gt=0, examples=[266424])):
    """Lista os jogadores da partida (útil para saber quem consultar em /player_profile)."""
    match_data = _load_match(match_id)
    return [
        PlayerListItem(**{k: p[k] for k in ("name", "nickname", "team", "jersey_number", "played")})
        for p in list_players(match_data["lineups"])
    ]


@app.post("/events", response_model=EventsResponse, tags=["partida"])
def events(request: EventsRequest):
    """Lista eventos da partida com filtros por tipo, time, jogador e tempo."""
    match_data = _load_match(request.match_id)
    try:
        rows = query_events(match_data, event_type=request.event_type, team=request.team,
                            player=request.player_name, period=request.period, limit=request.limit)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    return EventsResponse(match_id=request.match_id, total=len(rows), events=rows)


@app.post("/compare_players", response_model=CompareResponse, tags=["jogador"])
def compare(request: CompareRequest):
    """Compara as estatísticas de dois jogadores da partida."""
    match_data = _load_match(request.match_id)
    try:
        result = compare_players(match_data, request.player_a, request.player_b, period=request.period)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    return CompareResponse(match_id=request.match_id, players=result)


@app.post("/ask", response_model=AskResponse, tags=["agente"])
def ask_agent(request: AskRequest):
    """Faz uma pergunta livre ao agente ReAct (ex.: "Quem deu mais passes na partida?")."""
    match_data = _load_match(request.match_id)
    result = _run_llm(lambda: ask(build_agent(match_data), request.question))
    return AskResponse(match_id=request.match_id, question=request.question, **result)
