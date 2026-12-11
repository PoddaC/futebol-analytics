"""Gera docs/exemplos.md com saídas reais do projeto (inclusive do LLM).

Uso (na raiz do projeto, com o .env configurado):
    python scripts/gerar_exemplos.py            # usa o clássico Real Madrid 0 x 4 Barcelona
    python scripts/gerar_exemplos.py 3869685    # ou outra partida
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.agent.agent import ask, build_agent  # noqa: E402
from app.agent.tools import compare_players  # noqa: E402
from app.core.events import extract_key_events  # noqa: E402
from app.core.player_stats import get_player_profile  # noqa: E402
from app.core.statsbomb_client import get_match_data  # noqa: E402
from app.llm.client import get_model  # noqa: E402
from app.llm.narrator import narrate_match  # noqa: E402
from app.llm.prompts import NARRATION_STYLES  # noqa: E402
from app.llm.summarizer import summarize_match  # noqa: E402

DEFAULT_MATCH = 266424  # La Liga 2015/16: Real Madrid 0 x 4 Barcelona
DEFAULT_PLAYER = "Neymar"
AGENT_QUESTIONS = ["Quem deu mais passes na partida?", "Qual jogador teve mais finalizações no primeiro tempo?"]


def code(content, lang="json"):
    return f"```{lang}\n{content}\n```\n"


def main():
    match_id = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_MATCH
    player = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_PLAYER

    print(f"Carregando partida {match_id}...")
    data = get_match_data(match_id)
    key = extract_key_events(data["events"])
    home, away = key["teams"]

    parts = [
        f"# Exemplos de saída\n\n"
        f"Gerado por `scripts/gerar_exemplos.py` em {date.today():%d/%m/%Y} com o modelo `{get_model()}`.\n\n"
        f"Partida: **{home} {key['score'][home]} x {key['score'][away]} {away}** (`match_id={match_id}`)\n",
        "## Eventos principais\n",
        code(json.dumps({k: key[k] for k in ("score", "goals", "cards")}, ensure_ascii=False, indent=2)),
        f"## Perfil de jogador ({player})\n",
        code(json.dumps(get_player_profile(data, player), ensure_ascii=False, indent=2)),
    ]

    print("Gerando sumarização...")
    parts += ["## Sumarização (LLM)\n", summarize_match(data) + "\n"]

    for style in NARRATION_STYLES:
        print(f"Gerando narração {style}...")
        parts += [f"## Narração: {style}\n", narrate_match(data, style) + "\n"]

    print("Comparando jogadores...")
    parts += ["## Comparação de jogadores (Neymar x Suárez)\n",
              code(json.dumps(compare_players(data, "Neymar", "Suárez"), ensure_ascii=False, indent=2))]

    agent = build_agent(data)
    for question in AGENT_QUESTIONS:
        print(f"Perguntando ao agente: {question}")
        result = ask(agent, question)
        tools_used = ", ".join(f"`{step['tool']}`({', '.join(f'{k}={v!r}' for k, v in step['args'].items())})"
                               for step in result["steps"]) or "nenhuma"
        parts += [f"## Agente: {question}\n", f"**Ferramentas usadas:** {tools_used}\n", result["answer"] + "\n"]

    output = Path(__file__).resolve().parents[1] / "docs" / "exemplos.md"
    output.write_text("\n".join(parts), encoding="utf-8")
    print(f"Pronto: {output}")


if __name__ == "__main__":
    main()
