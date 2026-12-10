"""Extração dos eventos principais de uma partida (gols, assistências, cartões, substituições)."""

import pandas as pd

from app.core.statsbomb_client import get_teams

SHOOTOUT_PERIOD = 5  # no StatsBomb, o período 5 é a disputa de pênaltis


def _col(events: pd.DataFrame, name: str) -> pd.Series:
    """Retorna a coluna se existir; senão, uma série vazia (nem toda partida tem todas as colunas)."""
    if name in events.columns:
        return events[name]
    return pd.Series([None] * len(events), index=events.index)


def _display_minute(row) -> int:
    # O StatsBomb conta o minuto a partir de 0; somamos 1 para ficar como na TV (ex.: 22 -> 23').
    return int(row["minute"]) + 1


def extract_goals(events: pd.DataFrame) -> list[dict]:
    """Gols marcados no tempo normal e na prorrogação (sem pênaltis da disputa), com assistência."""
    teams = get_teams(events)
    regular = events[events["period"] < SHOOTOUT_PERIOD]
    passes_by_id = events[events["type"] == "Pass"].set_index("id")

    goals = []
    shots = regular[(regular["type"] == "Shot") & (_col(regular, "shot_outcome") == "Goal")]
    for _, shot in shots.iterrows():
        assist = None
        key_pass_id = shot.get("shot_key_pass_id")
        if isinstance(key_pass_id, str) and key_pass_id in passes_by_id.index:
            key_pass = passes_by_id.loc[key_pass_id]
            if key_pass.get("pass_goal_assist") == True:  # noqa: E712 (a coluna tem True ou NaN)
                assist = key_pass["player"]
        goals.append({
            "minute": _display_minute(shot),
            "period": int(shot["period"]),
            "team": shot["team"],
            "player": shot["player"],
            "assist": assist,
            "type": shot.get("shot_type"),  # Open Play, Penalty, Free Kick...
            "body_part": shot.get("shot_body_part"),  # Right Foot, Left Foot, Head
            "technique": shot.get("shot_technique"),  # Normal, Volley, Lob...
            "own_goal": False,
        })

    # Gol contra: o evento "Own Goal Against" pertence ao time que sofreu o gol.
    for _, og in regular[regular["type"] == "Own Goal Against"].iterrows():
        scoring_team = next((t for t in teams if t != og["team"]), None)
        goals.append({
            "minute": _display_minute(og),
            "period": int(og["period"]),
            "team": scoring_team,
            "player": og["player"],
            "assist": None,
            "type": "Own Goal",
            "body_part": None,
            "technique": None,
            "own_goal": True,
        })

    return sorted(goals, key=lambda g: (g["period"], g["minute"]))


def extract_cards(events: pd.DataFrame) -> list[dict]:
    """Cartões amarelos e vermelhos (por falta ou por comportamento)."""
    cards = []
    for column in ("foul_committed_card", "bad_behaviour_card"):
        rows = events[_col(events, column).notna()]
        for _, row in rows.iterrows():
            cards.append({
                "minute": _display_minute(row),
                "period": int(row["period"]),
                "team": row["team"],
                "player": row["player"],
                "card": row[column],
            })
    return sorted(cards, key=lambda c: (c["period"], c["minute"]))


def extract_substitutions(events: pd.DataFrame) -> list[dict]:
    subs = events[events["type"] == "Substitution"]
    return [
        {
            "minute": _display_minute(row),
            "period": int(row["period"]),
            "team": row["team"],
            "player_out": row["player"],
            "player_in": row.get("substitution_replacement"),
        }
        for _, row in subs.iterrows()
    ]


def extract_timeline(events: pd.DataFrame) -> list[dict]:
    """Gols, cartões e substituições numa única lista em ordem cronológica, com o placar após cada gol.

    Usada pela interface (linha do tempo) e pelo LLM (evita que o modelo embaralhe a ordem dos fatos).
    """
    teams = get_teams(events)
    items = []
    for g in extract_goals(events):
        items.append({"kind": "goal", **g})
    for c in extract_cards(events):
        items.append({"kind": "card", **c})
    for s in extract_substitutions(events):
        items.append({"kind": "substitution", **s})

    # ordem: período, minuto; no mesmo minuto, gol antes de cartão antes de substituição
    order = {"goal": 0, "card": 1, "substitution": 2}
    items.sort(key=lambda i: (i["period"], i["minute"], order[i["kind"]]))

    score = {team: 0 for team in teams}
    for item in items:
        if item["kind"] == "goal":
            score[item["team"]] = score.get(item["team"], 0) + 1
            item["score_after"] = dict(score)
    return items


def extract_shootout(events: pd.DataFrame) -> dict | None:
    """Resultado da disputa de pênaltis, se houver."""
    shootout = events[(events["period"] == SHOOTOUT_PERIOD) & (events["type"] == "Shot")]
    if shootout.empty:
        return None
    scored = shootout[_col(shootout, "shot_outcome") == "Goal"]
    return {team: int((scored["team"] == team).sum()) for team in get_teams(events)}


def get_score(events: pd.DataFrame) -> dict:
    """Placar final (sem contar a disputa de pênaltis)."""
    goals = extract_goals(events)
    return {team: sum(1 for g in goals if g["team"] == team) for team in get_teams(events)}


def extract_key_events(events: pd.DataFrame) -> dict:
    """Junta tudo o que é relevante para sumarizar a partida."""
    return {
        "teams": get_teams(events),
        "score": get_score(events),
        "goals": extract_goals(events),
        "cards": extract_cards(events),
        "substitutions": extract_substitutions(events),
        "penalty_shootout": extract_shootout(events),
    }
