"""Agente ReAct (LangChain + Groq) que responde perguntas sobre uma partida.

O ciclo ReAct: o modelo raciocina sobre a pergunta, escolhe uma ferramenta (tool), recebe o
resultado (observação) e repete até ter informação suficiente para responder.
As ferramentas são as funções de app/agent/tools.py, presas à partida escolhida.
"""

import json
import os
from typing import Literal, Optional

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool

from app.agent import tools as match_tools
from app.core.events import extract_key_events
from app.llm.client import DEFAULT_MODEL, LLMConfigError
from app.llm.context import build_match_context

load_dotenv()

Stat = Literal[tuple(match_tools.STATS)]
EventType = Literal[tuple(match_tools.EVENT_TYPES)]

SYSTEM_PROMPT = """Você é um analista de futebol que responde perguntas sobre UMA partida específica: {match}.

Como trabalhar:
- Use as ferramentas para buscar os números. Nunca responda estatísticas de cabeça.
- "Primeiro tempo" = tempo 1, "segundo tempo" = tempo 2. Prorrogação = 3 e 4.
- Se uma ferramenta devolver erro, corrija os argumentos e tente de novo.
- Se a pergunta não puder ser respondida com os dados da partida, diga isso.

Como responder:
- Em português do Brasil, curto e direto, citando os números (ex.: "Jordi Alba, com 85 passes").
- Em empates, cite todos os empatados.
"""


def _as_json(data) -> str:
    return json.dumps(data, ensure_ascii=False, default=str)


def build_tools(match_data: dict) -> list:
    """Cria as ferramentas do agente, já presas aos dados da partida escolhida."""

    def safe(function, *args, **kwargs) -> str:
        try:
            return _as_json(function(match_data, *args, **kwargs))
        except ValueError as error:  # argumento inválido: devolve o erro para o agente corrigir
            return _as_json({"erro": str(error)})

    @tool
    def info_partida() -> str:
        """Placar final, placar do intervalo, pênaltis e a linha do tempo da partida
        (gols com assistência, cartões e substituições, em ordem cronológica)."""
        context = build_match_context(match_data)
        return _as_json({k: v for k, v in context.items() if k != "estatisticas_dos_times"})

    @tool
    def estatisticas_dos_times() -> str:
        """Estatísticas coletivas de cada time na partida inteira: posse estimada, passes, precisão,
        finalizações, finalizações no alvo, xG, faltas e escanteios."""
        return _as_json(build_match_context(match_data)["estatisticas_dos_times"])

    @tool(parse_docstring=True)
    def ranking_jogadores(estatistica: Stat, tempo: Optional[int] = None,
                          time: Optional[str] = None, quantidade: int = 5) -> str:
        """Ranking dos jogadores por uma estatística. Use para perguntas do tipo "quem deu mais passes?"
        ou "quem finalizou mais no primeiro tempo?".

        Args:
            estatistica: estatística usada para ordenar.
            tempo: 1 = primeiro tempo, 2 = segundo tempo, 3/4 = prorrogação. Vazio = jogo inteiro.
            time: nome do time para filtrar (opcional).
            quantidade: quantos jogadores retornar.
        """
        return safe(match_tools.rank_players, estatistica, period=tempo, team=time, top=quantidade)

    @tool(parse_docstring=True)
    def comparar_jogadores(jogador_a: str, jogador_b: str, tempo: Optional[int] = None) -> str:
        """Compara as estatísticas de dois jogadores lado a lado (passes, finalizações, gols, desarmes...).

        Args:
            jogador_a: nome ou apelido do primeiro jogador (ex.: "Neymar").
            jogador_b: nome ou apelido do segundo jogador (ex.: "Suárez").
            tempo: 1 = primeiro tempo, 2 = segundo tempo. Vazio = jogo inteiro.
        """
        return safe(match_tools.compare_players, jogador_a, jogador_b, period=tempo)

    @tool(parse_docstring=True)
    def consultar_eventos(tipo: Optional[EventType] = None, time: Optional[str] = None,
                          jogador: Optional[str] = None, tempo: Optional[int] = None, limite: int = 20) -> str:
        """Lista eventos específicos da partida (minuto, time, jogador, tipo e detalhe).
        Ex.: finalizações do Neymar, cartões do Real Madrid, faltas no segundo tempo.

        Args:
            tipo: tipo de evento (opcional).
            time: nome do time (opcional).
            jogador: nome ou apelido do jogador (opcional).
            tempo: 1 = primeiro tempo, 2 = segundo tempo (opcional).
            limite: máximo de eventos retornados.
        """
        return safe(match_tools.query_events, event_type=tipo, team=time, player=jogador, period=tempo, limit=limite)

    @tool(parse_docstring=True)
    def contar_eventos(tipo: EventType, tempo: Optional[int] = None) -> str:
        """Conta quantos eventos de um tipo cada time teve. Ex.: quantas faltas cada time cometeu.

        Args:
            tipo: tipo de evento.
            tempo: 1 = primeiro tempo, 2 = segundo tempo. Vazio = jogo inteiro.
        """
        return safe(match_tools.count_events, tipo, period=tempo)

    return [info_partida, estatisticas_dos_times, ranking_jogadores, comparar_jogadores,
            consultar_eventos, contar_eventos]


def default_model():
    """Modelo da Groq usado pelo agente (o mesmo do .env)."""
    from langchain_groq import ChatGroq

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key == "sua_chave_aqui":
        raise LLMConfigError("GROQ_API_KEY não configurada. Copie .env.example para .env e preencha a chave.")
    model = os.getenv("GROQ_MODEL", DEFAULT_MODEL)
    extra = {"reasoning_effort": "low"} if model.startswith("openai/gpt-oss") else {}
    return ChatGroq(model=model, api_key=api_key, temperature=0, max_tokens=2048, **extra)


def build_agent(match_data: dict, model=None):
    """Monta o agente ReAct para a partida. `model` permite trocar o LLM (os testes usam um modelo falso)."""
    key = extract_key_events(match_data["events"])
    home, away = key["teams"]
    match = f"{home} {key['score'][home]} x {key['score'][away]} {away}"
    return create_agent(
        model=model or default_model(),
        tools=build_tools(match_data),
        system_prompt=SYSTEM_PROMPT.format(match=match),
    )


def ask(agent, question: str, history: list[dict] | None = None) -> dict:
    """Faz uma pergunta ao agente.

    Args:
        history: conversas anteriores, como [{"role": "user"|"assistant", "content": "..."}].

    Returns:
        {"answer": texto final, "steps": [{"tool", "args", "result"}, ...]} — os passos mostram
        quais ferramentas o agente usou (o "Act" e o "Observation" do ReAct).
    """
    messages = []
    for item in history or []:
        cls = HumanMessage if item["role"] == "user" else AIMessage
        messages.append(cls(content=item["content"]))
    messages.append(HumanMessage(content=question))

    result = agent.invoke({"messages": messages}, config={"recursion_limit": 12})
    new_messages = result["messages"][len(messages):]

    steps, calls = [], {}
    for message in new_messages:
        if isinstance(message, AIMessage):
            for call in message.tool_calls:
                calls[call["id"]] = call
        elif isinstance(message, ToolMessage):
            call = calls.get(message.tool_call_id, {})
            steps.append({"tool": call.get("name", message.name), "args": call.get("args", {}),
                          "result": message.content})

    final = next((m for m in reversed(new_messages) if isinstance(m, AIMessage) and not m.tool_calls), None)
    answer = final.content if final else "Não consegui chegar a uma resposta. Tente reformular a pergunta."
    if isinstance(answer, list):  # alguns modelos devolvem o texto em blocos
        answer = "".join(part.get("text", "") for part in answer if isinstance(part, dict))
    return {"answer": answer.strip(), "steps": steps}
