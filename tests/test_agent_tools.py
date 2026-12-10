"""Testes das consultas usadas pelo agente e da linha do tempo (offline)."""

import pandas as pd
import pytest

from app.agent.tools import compare_players, count_events, query_events, rank_players
from app.core.events import extract_timeline
from app.core.player_stats import find_player
from app.llm.context import build_match_context
from tests.test_core import make_match


def test_rank_players():
    ranking = rank_players(make_match(), "assistencias", top=1)
    assert ranking == [{"jogador": "Ana", "time": "Time A", "assistencias": 1}]


def test_rank_players_by_period():
    # Lucas só finalizou no 2º tempo
    first_half = rank_players(make_match(), "finalizacoes", period=1)
    assert next(r for r in first_half if r["jogador"] == "Lucas Lima")["finalizacoes"] == 0
    second_half = rank_players(make_match(), "finalizacoes", period=2, top=1)
    assert second_half[0]["jogador"] == "Lucas Lima"


def test_rank_players_invalid_stat():
    with pytest.raises(ValueError):
        rank_players(make_match(), "golaços")


def test_compare_players():
    result = compare_players(make_match(), "ana", "lucas")
    assert result["Ana"]["desarmes"] == 1
    assert result["Lucas Lima"]["finalizacoes"] == 1


def test_query_events():
    goals = query_events(make_match(), event_type="gol")
    assert len(goals) == 1 and goals[0]["jogador"] == "João" and goals[0]["minuto"] == 20
    assert query_events(make_match(), event_type="cartao", team="time b")[0]["detalhe"] == "Yellow Card"
    assert query_events(make_match(), player="ana", period=2) == []


def test_count_events():
    assert count_events(make_match(), "finalizacao") == {"Time A": 1, "Time B": 1}


def test_timeline_is_chronological_with_score():
    timeline = extract_timeline(make_match()["events"])
    assert [item["kind"] for item in timeline] == ["goal", "card"]
    assert timeline[0]["score_after"] == {"Time A": 1, "Time B": 0}


def test_llm_context_has_ordered_timeline():
    context = build_match_context(make_match())
    assert context["placar_no_intervalo"] == "Time A 1 x 0 Time B"
    assert context["linha_do_tempo"][0].startswith("20' (1º tempo) GOL Time A")


def test_find_player_prefers_nickname():
    # "suarez" deve achar Luis Suárez (apelido), não Isco (que tem Suárez no nome completo)
    lineups = {"Time": pd.DataFrame([
        {"player_id": 1, "player_name": "Francisco Román Alarcón Suárez", "player_nickname": "Isco",
         "jersey_number": 22, "positions": [{"from": "00:00", "to": None}]},
        {"player_id": 2, "player_name": "Luis Alberto Suárez Díaz", "player_nickname": "Luis Suárez",
         "jersey_number": 9, "positions": [{"from": "00:00", "to": None}]},
    ])}
    assert find_player(lineups, "suarez")["player_id"] == 2
