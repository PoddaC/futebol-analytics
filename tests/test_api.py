"""Testes da API. O StatsBomb e a Groq são simulados: rodam offline e sem gastar tokens."""

import pytest
from fastapi.testclient import TestClient

from app.api import main
from app.core.statsbomb_client import MatchNotFoundError
from app.llm import client as llm_client
from tests.test_core import make_match


@pytest.fixture
def api(monkeypatch):
    prompts = []

    def fake_get_match_data(match_id):
        if match_id != 1:
            raise MatchNotFoundError(f"Partida {match_id} não encontrada.")
        return make_match()

    def fake_chat(system, user, **kwargs):
        prompts.append({"system": system, "user": user})
        return "Texto gerado pelo LLM."

    monkeypatch.setattr(main, "get_match_data", fake_get_match_data)
    monkeypatch.setattr(llm_client, "chat", fake_chat)
    test_client = TestClient(main.app)
    test_client.prompts = prompts
    return test_client


def test_match_summary(api):
    response = api.post("/match_summary", json={"match_id": 1})
    assert response.status_code == 200
    body = response.json()
    assert body["score"] == {"Time A": 1, "Time B": 0}
    assert body["goals"][0]["assist"] == "Ana"
    assert body["summary"] == "Texto gerado pelo LLM."
    # O LLM recebe o placar e usa o apelido do jogador
    assert "Time A 1 x 0 Time B" in api.prompts[0]["user"]


def test_player_profile(api):
    response = api.post("/player_profile", json={"match_id": 1, "player_name": "ana"})
    assert response.status_code == 200
    assert response.json()["stats"]["assists"] == 1


def test_player_not_found(api):
    response = api.post("/player_profile", json={"match_id": 1, "player_name": "Pelé"})
    assert response.status_code == 404


def test_match_not_found(api):
    response = api.post("/match_summary", json={"match_id": 999})
    assert response.status_code == 404


@pytest.mark.parametrize("style", ["formal", "humoristico", "tecnico"])
def test_narration_styles(api, style):
    response = api.post("/narration", json={"match_id": 1, "style": style})
    assert response.status_code == 200
    assert response.json()["style"] == style


def test_narration_invalid_style(api):
    response = api.post("/narration", json={"match_id": 1, "style": "poetico"})
    assert response.status_code == 422  # rejeitado pelo Pydantic


def test_players(api):
    response = api.get("/players", params={"match_id": 1})
    assert response.status_code == 200
    assert {p["name"] for p in response.json()} == {"Ana Souza", "João Silva", "Lucas Lima"}


def test_missing_api_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(llm_client.LLMConfigError):
        llm_client.chat("system", "user")


def test_events_with_filters(api):
    response = api.post("/events", json={"match_id": 1, "event_type": "cartao", "team": "Time B"})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1 and body["events"][0]["detalhe"] == "Yellow Card"


def test_events_invalid_type(api):
    response = api.post("/events", json={"match_id": 1, "event_type": "golaço"})
    assert response.status_code == 422


def test_compare_players(api):
    response = api.post("/compare_players", json={"match_id": 1, "player_a": "ana", "player_b": "lucas"})
    assert response.status_code == 200
    assert response.json()["players"]["Ana"]["assistencias"] == 1


def test_compare_player_not_found(api):
    response = api.post("/compare_players", json={"match_id": 1, "player_a": "ana", "player_b": "Pelé"})
    assert response.status_code == 404


def test_ask_agent(api, monkeypatch):
    from langchain_core.messages import AIMessage

    from app.agent import agent as agent_module
    from tests.test_agent import fake_model, tool_call

    monkeypatch.setattr(agent_module, "default_model", lambda: fake_model(
        tool_call("ranking_jogadores", {"estatistica": "passes", "quantidade": 1}),
        AIMessage(content="Lucas Lima deu mais passes."),
    ))
    response = api.post("/ask", json={"match_id": 1, "question": "Quem deu mais passes?"})
    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "Lucas Lima deu mais passes."
    assert body["steps"][0]["tool"] == "ranking_jogadores"
