"""Monta um resumo compacto da partida para enviar ao LLM.

Mandamos só o essencial, já em português e em ordem cronológica, em vez dos milhares de
eventos brutos: gasta menos tokens e reduz a chance de o modelo inventar ou embaralhar fatos.
"""

import json

from app.core.events import extract_key_events, extract_timeline
from app.core.team_stats import compute_team_stats, display_names

PERIOD_NAMES = {1: "1º tempo", 2: "2º tempo", 3: "1º tempo da prorrogação", 4: "2º tempo da prorrogação",
                5: "disputa de pênaltis"}

CARD_NAMES = {"Yellow Card": "amarelo", "Second Yellow": "segundo amarelo (expulsão)",
              "Red Card": "vermelho direto (expulsão)"}
BODY_PARTS = {"Right Foot": "pé direito", "Left Foot": "pé esquerdo", "Head": "cabeça", "Other": "outra parte do corpo"}
TECHNIQUES = {"Lob": "por cobertura (cavadinha)", "Volley": "de voleio", "Half Volley": "de meio-voleio",
              "Overhead Kick": "de bicicleta", "Backheel": "de calcanhar", "Diving Header": "de peixinho"}
GOAL_TYPES = {"Open Play": "jogada", "Penalty": "pênalti", "Free Kick": "cobrança de falta", "Corner": "escanteio",
              "Own Goal": "gol contra"}


def _describe(item: dict, n) -> str:
    """Uma linha de texto para cada acontecimento (ex.: "11' (1º tempo) GOL Barcelona: ...")."""
    when = f"{item['minute']}' ({PERIOD_NAMES[item['period']]})"
    if item["kind"] == "goal":
        how = GOAL_TYPES.get(item["type"], "jogada")
        if item.get("body_part"):
            how += f", finalização de {BODY_PARTS.get(item['body_part'], item['body_part'])}"
        if item.get("technique") in TECHNIQUES:
            how += f" {TECHNIQUES[item['technique']]}"
        assist = f", assistência de {n(item['assist'])}" if item.get("assist") else ", sem assistência"
        placar = " x ".join(f"{team} {goals}" for team, goals in item["score_after"].items())
        return f"{when} GOL {item['team']}: {n(item['player'])} ({how}{assist}). Placar: {placar}"
    if item["kind"] == "card":
        return f"{when} CARTÃO {CARD_NAMES.get(item['card'], item['card'])} para {n(item['player'])} ({item['team']})"
    return f"{when} SUBSTITUIÇÃO {item['team']}: sai {n(item['player_out'])}, entra {n(item['player_in'])}"


def build_match_context(match_data: dict) -> dict:
    events, lineups = match_data["events"], match_data["lineups"]
    key = extract_key_events(events)
    names = display_names(lineups)

    def n(player):
        return names.get(player, player) if player else None

    home, away = key["teams"]
    halftime = {team: sum(1 for g in key["goals"] if g["team"] == team and g["period"] == 1)
                for team in key["teams"]}

    return {
        "mandante": home,
        "visitante": away,
        "placar_final": f"{home} {key['score'][home]} x {key['score'][away]} {away}",
        "placar_no_intervalo": f"{home} {halftime[home]} x {halftime[away]} {away}",
        "disputa_de_penaltis": key["penalty_shootout"],
        "linha_do_tempo": [_describe(item, n) for item in extract_timeline(events)],
        "estatisticas_dos_times": compute_team_stats(events),
    }


def context_as_text(context: dict) -> str:
    return json.dumps(context, ensure_ascii=False, indent=1)
