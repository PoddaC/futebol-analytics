"""Consultas sobre a partida que o agente ReAct (e a interface) vão usar.

São funções Python puras: recebem os dados da partida e devolvem listas/dicionários.
Amanhã elas viram "tools" do LangChain; a interface também usa as mesmas funções
para a comparação de jogadores e os filtros de eventos.
"""

import pandas as pd

from app.core.events import SHOOTOUT_PERIOD, _col
from app.core.player_stats import compute_player_stats, find_player, list_players
from app.core.team_stats import display_names

# Nome da estatística em português -> chave usada em compute_player_stats
STATS = {
    "passes": "passes",
    "passes_certos": "passes_completed",
    "precisao_de_passe": "pass_accuracy",
    "passes_decisivos": "key_passes",
    "assistencias": "assists",
    "finalizacoes": "shots",
    "finalizacoes_no_alvo": "shots_on_target",
    "gols": "goals",
    "xg": "xg",
    "desarmes": "tackles",
    "interceptacoes": "interceptions",
    "dribles": "dribbles",
    "faltas": "fouls_committed",
}

# Tipo de evento em português -> filtro sobre os eventos do StatsBomb
EVENT_TYPES = {
    "gol": lambda ev: (ev["type"] == "Shot") & (_col(ev, "shot_outcome") == "Goal"),
    "finalizacao": lambda ev: ev["type"] == "Shot",
    "passe": lambda ev: ev["type"] == "Pass",
    "assistencia": lambda ev: (ev["type"] == "Pass") & (_col(ev, "pass_goal_assist") == True),  # noqa: E712
    "cartao": lambda ev: _col(ev, "foul_committed_card").notna() | _col(ev, "bad_behaviour_card").notna(),
    "falta": lambda ev: ev["type"] == "Foul Committed",
    "desarme": lambda ev: (ev["type"] == "Duel") & (_col(ev, "duel_type") == "Tackle"),
    "interceptacao": lambda ev: ev["type"] == "Interception",
    "drible": lambda ev: ev["type"] == "Dribble",
    "substituicao": lambda ev: ev["type"] == "Substitution",
    "impedimento": lambda ev: ev["type"] == "Offside",
}


def _check_period(period: int | None):
    if period is not None and period not in (1, 2, 3, 4):
        raise ValueError("period deve ser 1 (1º tempo), 2 (2º tempo), 3 ou 4 (prorrogação).")


def players_stats_table(match_data: dict, period: int | None = None) -> pd.DataFrame:
    """Uma linha por jogador que entrou em campo, com todas as estatísticas (opcionalmente de um tempo só)."""
    _check_period(period)
    events, lineups = match_data["events"], match_data["lineups"]
    rows = []
    for p in list_players(lineups):
        if not p["played"]:
            continue
        stats = compute_player_stats(events, p["player_id"], period=period)
        rows.append({"jogador": p["nickname"] or p["name"], "nome_completo": p["name"], "time": p["team"],
                     **{pt: stats[en] for pt, en in STATS.items()}})
    return pd.DataFrame(rows)


def rank_players(match_data: dict, stat: str, period: int | None = None,
                 team: str | None = None, top: int = 5) -> list[dict]:
    """Ranking de jogadores por uma estatística. Ex.: quem deu mais passes no 1º tempo."""
    if stat not in STATS:
        raise ValueError(f"Estatística inválida: {stat}. Use uma de: {', '.join(STATS)}")
    table = players_stats_table(match_data, period)
    if team:
        table = table[table["time"].str.lower() == team.lower()]
    table = table.sort_values(stat, ascending=False).head(top)
    return [{"jogador": r["jogador"], "time": r["time"], stat: r[stat]} for _, r in table.iterrows()]


def compare_players(match_data: dict, player_a: str, player_b: str, period: int | None = None) -> dict:
    """Estatísticas de dois jogadores lado a lado."""
    _check_period(period)
    lineups, events = match_data["lineups"], match_data["events"]
    result = {}
    for query in (player_a, player_b):
        player = find_player(lineups, query)
        if player is None:
            raise ValueError(f"Jogador '{query}' não encontrado na partida.")
        stats = compute_player_stats(events, player["player_id"], period=period)
        result[player["nickname"] or player["name"]] = {
            "time": player["team"], **{pt: stats[en] for pt, en in STATS.items()}
        }
    return result


def query_events(match_data: dict, event_type: str | None = None, team: str | None = None,
                 player: str | None = None, period: int | None = None, limit: int = 30) -> list[dict]:
    """Lista eventos da partida filtrando por tipo, time, jogador e/ou tempo."""
    _check_period(period)
    events, lineups = match_data["events"], match_data["lineups"]
    ev = events[events["period"] < SHOOTOUT_PERIOD]

    if event_type:
        if event_type not in EVENT_TYPES:
            raise ValueError(f"Tipo de evento inválido: {event_type}. Use um de: {', '.join(EVENT_TYPES)}")
        ev = ev[EVENT_TYPES[event_type](ev)]
    if team:
        ev = ev[ev["team"].str.lower() == team.lower()]
    if player:
        found = find_player(lineups, player)
        if found is None:
            raise ValueError(f"Jogador '{player}' não encontrado na partida.")
        ev = ev[ev["player_id"] == found["player_id"]]
    if period:
        ev = ev[ev["period"] == period]

    names = display_names(lineups)
    rows = []
    for _, e in ev.head(limit).iterrows():
        detail = None
        for column in ("shot_outcome", "pass_outcome", "foul_committed_card", "bad_behaviour_card",
                       "duel_outcome", "substitution_replacement"):
            value = e.get(column)
            if isinstance(value, str):
                detail = names.get(value, value)
                break
        rows.append({"minuto": int(e["minute"]) + 1, "tempo": int(e["period"]), "time": e["team"],
                     "jogador": names.get(e["player"], e["player"]) if isinstance(e["player"], str) else None,
                     "tipo": e["type"], "detalhe": detail})
    return rows


def count_events(match_data: dict, event_type: str, period: int | None = None) -> dict:
    """Total de um tipo de evento por time. Ex.: quantas finalizações cada time teve no 2º tempo."""
    rows = query_events(match_data, event_type=event_type, period=period, limit=10_000)
    counts = {}
    for row in rows:
        counts[row["time"]] = counts.get(row["time"], 0) + 1
    return counts
