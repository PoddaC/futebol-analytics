"""Testes do núcleo com uma partida fictícia (rodam offline, sem chamar a API)."""

import pandas as pd

from app.core.events import extract_key_events
from app.core.player_stats import find_player, get_player_profile

NAN = float("nan")


def _event(i, type_, team, player, player_id, period=1, minute=10, **extra):
    base = {"id": f"e{i}", "index": i, "type": type_, "team": team, "player": player,
            "player_id": player_id, "period": period, "minute": minute, "second": 0}
    base.update(extra)
    return base


def make_match():
    events = pd.DataFrame([
        _event(0, "Starting XI", "Time A", None, None, minute=0),
        _event(1, "Starting XI", "Time B", None, None, minute=0),
        _event(2, "Pass", "Time A", "Ana", 1, minute=19, pass_goal_assist=True, pass_shot_assist=NAN),
        _event(3, "Shot", "Time A", "João", 2, minute=19, shot_outcome="Goal",
               shot_key_pass_id="e2", shot_type="Open Play", shot_statsbomb_xg=0.4),
        _event(4, "Pass", "Time B", "Lucas", 3, minute=30, pass_outcome="Incomplete"),
        _event(5, "Duel", "Time A", "Ana", 1, minute=40, duel_type="Tackle"),
        _event(6, "Foul Committed", "Time B", "Lucas", 3, period=2, minute=60,
               foul_committed_card="Yellow Card"),
        _event(7, "Shot", "Time B", "Lucas", 3, period=2, minute=89, shot_outcome="Saved",
               shot_statsbomb_xg=0.1),
    ])
    lineups = {
        "Time A": pd.DataFrame([
            {"player_id": 1, "player_name": "Ana Souza", "player_nickname": "Ana", "jersey_number": 10,
             "positions": [{"from": "00:00", "to": None}]},
            {"player_id": 2, "player_name": "João Silva", "player_nickname": None, "jersey_number": 9,
             "positions": [{"from": "00:00", "to": "70:00"}]},
        ]),
        "Time B": pd.DataFrame([
            {"player_id": 3, "player_name": "Lucas Lima", "player_nickname": None, "jersey_number": 7,
             "positions": [{"from": "00:00", "to": None}]},
        ]),
    }
    return {"events": events, "lineups": lineups}


def test_key_events():
    key = extract_key_events(make_match()["events"])
    assert key["teams"] == ["Time A", "Time B"]
    assert key["score"] == {"Time A": 1, "Time B": 0}
    assert key["goals"][0]["player"] == "João"
    assert key["goals"][0]["assist"] == "Ana"
    assert key["cards"][0]["card"] == "Yellow Card"
    assert key["penalty_shootout"] is None


def test_find_player_ignores_accents_and_case():
    lineups = make_match()["lineups"]
    assert find_player(lineups, "joao")["player_id"] == 2
    assert find_player(lineups, "LUCAS")["player_id"] == 3
    assert find_player(lineups, "ninguém") is None


def test_player_profile():
    profile = get_player_profile(make_match(), "Ana")
    assert profile["team"] == "Time A"
    assert profile["stats"]["assists"] == 1
    assert profile["stats"]["tackles"] == 1

    lucas = get_player_profile(make_match(), "Lucas")["stats"]
    assert lucas["passes"] == 1 and lucas["passes_completed"] == 0
    assert lucas["shots"] == 1 and lucas["shots_on_target"] == 1

    assert get_player_profile(make_match(), "João")["minutes_played"] == 70
