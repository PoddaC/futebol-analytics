"""Monta um resumo compacto da partida para enviar ao LLM.

Mandamos só o essencial (placar, gols, cartões, estatísticas) em vez dos milhares de
eventos brutos: gasta menos tokens e reduz a chance de o modelo inventar coisas.
"""

import json

from app.core.events import extract_key_events
from app.core.team_stats import compute_team_stats, display_names

PERIOD_NAMES = {1: "1º tempo", 2: "2º tempo", 3: "1º tempo da prorrogação", 4: "2º tempo da prorrogação",
                5: "disputa de pênaltis"}


def build_match_context(match_data: dict) -> dict:
    events, lineups = match_data["events"], match_data["lineups"]
    key = extract_key_events(events)
    names = display_names(lineups)

    def n(player):
        return names.get(player, player) if player else None

    home, away = key["teams"]
    return {
        "mandante": home,
        "visitante": away,
        "placar": f"{home} {key['score'][home]} x {key['score'][away]} {away}",
        "disputa_de_penaltis": key["penalty_shootout"],
        "gols": [
            {"minuto": g["minute"], "periodo": PERIOD_NAMES[g["period"]], "time": g["team"],
             "autor": n(g["player"]), "assistencia": n(g["assist"]), "tipo": g["type"],
             "gol_contra": g["own_goal"]}
            for g in key["goals"]
        ],
        "cartoes": [
            {"minuto": c["minute"], "time": c["team"], "jogador": n(c["player"]), "cartao": c["card"]}
            for c in key["cards"]
        ],
        "substituicoes": [
            {"minuto": s["minute"], "time": s["team"], "saiu": n(s["player_out"]), "entrou": n(s["player_in"])}
            for s in key["substitutions"]
        ],
        "estatisticas_dos_times": compute_team_stats(events),
    }


def context_as_text(context: dict) -> str:
    return json.dumps(context, ensure_ascii=False, indent=1)
