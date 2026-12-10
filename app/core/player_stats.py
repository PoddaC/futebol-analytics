"""Perfil e estatísticas de jogadores de uma partida."""

import unicodedata

import pandas as pd

from app.core.events import SHOOTOUT_PERIOD, _col


def _normalize(text: str) -> str:
    """Minúsculas e sem acento, para buscar 'messi' e achar 'Lionel Andrés Messi Cuccittini'."""
    text = unicodedata.normalize("NFKD", str(text))
    return "".join(c for c in text if not unicodedata.combining(c)).lower().strip()


def _to_minutes(clock: str) -> float:
    """Converte 'mm:ss' em minutos."""
    minutes, seconds = clock.split(":")
    return int(minutes) + int(seconds) / 60


def _match_end_minute(events: pd.DataFrame) -> float:
    played = events[events["period"] < SHOOTOUT_PERIOD]
    return float((played["minute"] + played["second"] / 60).max())


def list_players(lineups: dict) -> list[dict]:
    """Todos os jogadores relacionados, com time, apelido e se entraram em campo."""
    players = []
    for team, df in lineups.items():
        for _, row in df.iterrows():
            nickname = row.get("player_nickname")
            players.append({
                "player_id": int(row["player_id"]),
                "name": row["player_name"],
                "nickname": nickname if isinstance(nickname, str) else None,
                "team": team,
                "jersey_number": int(row["jersey_number"]),
                "played": len(row["positions"]) > 0,
            })
    return players


def find_player(lineups: dict, query: str) -> dict | None:
    """Busca um jogador pelo nome ou apelido (parcial, sem diferenciar acentos)."""
    q = _normalize(query)
    candidates = list_players(lineups)
    for p in candidates:  # 1º: correspondência exata
        if q in (_normalize(p["name"]), _normalize(p["nickname"] or "")):
            return p
    # 2º: parcial no apelido (o nome conhecido); 3º: parcial no nome completo.
    # Assim "suarez" acha Luis Suárez, e não Isco (Francisco Román Alarcón Suárez).
    for field in ("nickname", "name"):
        for p in sorted(candidates, key=lambda c: not c["played"]):  # prioriza quem jogou
            if q in _normalize(p[field] or ""):
                return p
    return None


def minutes_played(lineups: dict, player_id: int, match_end: float) -> int:
    for df in lineups.values():
        row = df[df["player_id"] == player_id]
        if row.empty:
            continue
        positions = row.iloc[0]["positions"]
        if not positions:
            return 0
        start = _to_minutes(positions[0]["from"])
        end_clock = positions[-1]["to"]
        end = _to_minutes(end_clock) if end_clock else match_end
        return round(end - start)
    return 0


def compute_player_stats(events: pd.DataFrame, player_id: int, period: int | None = None) -> dict:
    """Estatísticas de um jogador. Se `period` for informado (1 = 1º tempo, 2 = 2º tempo...), filtra por ele."""
    ev = events[(events["player_id"] == player_id) & (events["period"] < SHOOTOUT_PERIOD)]
    if period is not None:
        ev = ev[ev["period"] == period]

    passes = ev[ev["type"] == "Pass"]
    completed = passes[_col(passes, "pass_outcome").isna()]
    shots = ev[ev["type"] == "Shot"]
    shot_outcome = _col(shots, "shot_outcome")
    tackles = ev[(ev["type"] == "Duel") & (_col(ev, "duel_type") == "Tackle")]

    return {
        "passes": len(passes),
        "passes_completed": len(completed),
        "pass_accuracy": round(100 * len(completed) / len(passes), 1) if len(passes) else 0.0,
        "key_passes": int((_col(passes, "pass_shot_assist") == True).sum()),  # noqa: E712
        "assists": int((_col(passes, "pass_goal_assist") == True).sum()),  # noqa: E712
        "shots": len(shots),
        "shots_on_target": int(shot_outcome.isin(["Goal", "Saved", "Saved To Post"]).sum()),
        "goals": int((shot_outcome == "Goal").sum()),
        "xg": round(float(_col(shots, "shot_statsbomb_xg").fillna(0).sum()), 2),
        "tackles": len(tackles),
        "interceptions": int((ev["type"] == "Interception").sum()),
        "dribbles": int((ev["type"] == "Dribble").sum()),
        "fouls_committed": int((ev["type"] == "Foul Committed").sum()),
    }


def get_player_profile(match_data: dict, player_query: str) -> dict | None:
    """Perfil completo de um jogador na partida (pronto para virar JSON)."""
    events, lineups = match_data["events"], match_data["lineups"]
    player = find_player(lineups, player_query)
    if player is None:
        return None

    return {
        "name": player["name"],
        "nickname": player["nickname"],
        "team": player["team"],
        "jersey_number": player["jersey_number"],
        "minutes_played": minutes_played(lineups, player["player_id"], _match_end_minute(events)),
        "stats": compute_player_stats(events, player["player_id"]),
    }
