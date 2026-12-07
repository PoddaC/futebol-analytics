"""Integração com a API aberta do StatsBomb (statsbombpy)."""

import warnings
from functools import lru_cache

import pandas as pd
from statsbombpy import sb

# O statsbombpy avisa a cada chamada que estamos usando dados abertos (sem credenciais).
warnings.filterwarnings("ignore", message="credentials were not supplied")


@lru_cache(maxsize=16)
def get_match_data(match_id: int) -> dict:
    """Retorna os dados brutos de uma partida.

    Args:
        match_id: ID da partida no StatsBomb (ex.: 3869685 = final da Copa 2022).

    Returns:
        dict com:
            - "events": DataFrame com todos os eventos da partida
            - "lineups": dict {nome_do_time: DataFrame com a escalação}
    """
    events = sb.events(match_id=match_id)
    lineups = sb.lineups(match_id=match_id)
    events = events.sort_values("index").reset_index(drop=True)
    return {"events": events, "lineups": lineups}


def get_teams(events: pd.DataFrame) -> list[str]:
    """Retorna os dois times da partida, mandante primeiro (ordem dos 'Starting XI')."""
    starting = events[events["type"] == "Starting XI"]
    teams = starting["team"].tolist()
    return teams if len(teams) == 2 else events["team"].dropna().unique().tolist()
