"""Testes do agente ReAct com um modelo falso (offline, sem gastar tokens).

O modelo falso devolve respostas pré-definidas: primeiro "decide" chamar uma ferramenta,
depois responde com o resultado. Assim testamos o ciclo ReAct inteiro: pergunta -> ferramenta
-> observação -> resposta final.
"""

import json

from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage

from app.agent.agent import ask, build_agent, build_tools
from tests.test_core import make_match


class FakeToolModel(FakeMessagesListChatModel):
    def bind_tools(self, tools, **kwargs):  # o modelo falso ignora as ferramentas; as respostas já estão prontas
        return self


def fake_model(*responses):
    return FakeToolModel(responses=list(responses))


def tool_call(name, args, call_id="call_1"):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id}])


def test_tools_have_schemas():
    tools = {t.name: t for t in build_tools(make_match())}
    assert set(tools) == {"info_partida", "estatisticas_dos_times", "ranking_jogadores",
                          "comparar_jogadores", "consultar_eventos", "contar_eventos"}
    schema = tools["ranking_jogadores"].args
    assert "passes" in schema["estatistica"]["enum"]  # o LLM recebe as estatísticas válidas


def test_agent_uses_tool_and_answers():
    model = fake_model(
        tool_call("ranking_jogadores", {"estatistica": "finalizacoes", "tempo": 2, "quantidade": 1}),
        AIMessage(content="Lucas Lima, com 1 finalização no segundo tempo."),
    )
    result = ask(build_agent(make_match(), model=model), "Quem finalizou mais no segundo tempo?")

    assert result["answer"] == "Lucas Lima, com 1 finalização no segundo tempo."
    assert len(result["steps"]) == 1
    step = result["steps"][0]
    assert step["tool"] == "ranking_jogadores"
    assert json.loads(step["result"])[0]["jogador"] == "Lucas Lima"


def test_agent_receives_tool_errors():
    model = fake_model(
        tool_call("comparar_jogadores", {"jogador_a": "Ana", "jogador_b": "Pelé"}),
        AIMessage(content="Não encontrei o Pelé nesta partida."),
    )
    result = ask(build_agent(make_match(), model=model), "Compare Ana e Pelé")
    assert "erro" in json.loads(result["steps"][0]["result"])
    assert "Pelé" in result["answer"]


def test_agent_with_history():
    model = fake_model(AIMessage(content="O Time A venceu por 1 a 0."))
    history = [{"role": "user", "content": "Oi"}, {"role": "assistant", "content": "Olá! Pergunte sobre a partida."}]
    result = ask(build_agent(make_match(), model=model), "Quem venceu?", history=history)
    assert result == {"answer": "O Time A venceu por 1 a 0.", "steps": []}
