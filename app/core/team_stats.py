"""Estatísticas por time e nomes de exibição dos jogadores."""

import pandas as pd

from app.core.events import SHOOTOUT_PERIOD, _col
from app.core.statsbomb_client import get_teams


def compute_team_stats(events: pd.DataFrame) -> dict:
    """Estatísticas coletivas de cada time (sem a disputa de pênaltis)."""
    ev = events[events["period"] < SHOOTOUT_PERIOD]
    total_passes = max(int((ev["type"] == "Pass").sum()), 1)

    stats = {}
    for team in get_teams(events):
        t = ev[ev["team"] == team]
        passes = t[t["type"] == "Pass"]
        shots = t[t["type"] == "Shot"]
        outcome = _col(shots, "shot_outcome")
        stats[team] = {
            # Posse estimada pela proporção de passes (o StatsBomb não traz posse pronta).
            "possession_pct": round(100 * len(passes) / total_passes, 1),
            "passes": len(passes),
            "pass_accuracy": round(100 * _col(passes, "pass_outcome").isna().mean(), 1) if len(passes) else 0.0,
            "shots": len(shots),
            "shots_on_target": int(outcome.isin(["Goal", "Saved", "Saved To Post"]).sum()),
            "xg": round(float(_col(shots, "shot_statsbomb_xg").fillna(0).sum()), 2),
            "fouls": int((t["type"] == "Foul Committed").sum()),
            "corners": int((_col(passes, "pass_type") == "Corner").sum()),
        }
    return stats


def display_names(lineups: dict) -> dict:
    """Mapa nome completo -> nome conhecido (ex.: 'Neymar da Silva Santos Junior' -> 'Neymar')."""
    names = {}
    for df in lineups.values():
        for _, row in df.iterrows():
            nickname = row.get("player_nickname")
            names[row["player_name"]] = nickname if isinstance(nickname, str) else row["player_name"]
    return names
