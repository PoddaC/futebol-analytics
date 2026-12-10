"""Catálogo de competições e partidas disponíveis nos dados abertos do StatsBomb."""

import warnings
from functools import lru_cache

import pandas as pd
from statsbombpy import sb

warnings.filterwarnings("ignore", message="credentials were not supplied")


@lru_cache(maxsize=1)
def list_competitions() -> pd.DataFrame:
    """Competições e temporadas, das mais recentes para as mais antigas."""
    comps = sb.competitions()
    comps = comps.sort_values(["season_name", "competition_name"], ascending=[False, True])
    comps["label"] = comps["competition_name"] + " " + comps["season_name"]
    return comps[["competition_id", "season_id", "competition_name", "season_name", "label"]].reset_index(drop=True)


@lru_cache(maxsize=64)
def list_matches(competition_id: int, season_id: int) -> pd.DataFrame:
    """Partidas de uma temporada, em ordem de data, com um rótulo pronto para exibir."""
    matches = sb.matches(competition_id=competition_id, season_id=season_id).sort_values(["match_date", "kick_off"])
    matches["label"] = (
        pd.to_datetime(matches["match_date"]).dt.strftime("%d/%m/%Y") + "  ·  "
        + matches["home_team"] + " " + matches["home_score"].astype(str) + " x "
        + matches["away_score"].astype(str) + " " + matches["away_team"]
    )
    columns = ["match_id", "label", "match_date", "home_team", "away_team", "home_score", "away_score"]
    optional = ["competition_stage", "stadium"]
    return matches[columns + [c for c in optional if c in matches.columns]].reset_index(drop=True)
