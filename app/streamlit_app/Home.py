"""Interface Streamlit (versão inicial).

Para rodar, na raiz do projeto:  streamlit run app/streamlit_app/Home.py
"""

import sys
from pathlib import Path

# Permite importar o pacote "app" quando o Streamlit roda este arquivo diretamente.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app.core.events import extract_key_events  # noqa: E402
from app.core.player_stats import get_player_profile, list_players  # noqa: E402
from app.core.statsbomb_client import MatchNotFoundError, get_match_data  # noqa: E402
from app.core.team_stats import display_names  # noqa: E402

st.set_page_config(page_title="Futebol Analytics", page_icon="⚽", layout="wide")

EXAMPLE_MATCHES = {
    "Real Madrid 0 x 4 Barcelona (La Liga 2015/16)": 266424,
    "Barcelona 1 x 2 Real Madrid (La Liga 2015/16)": 267533,
    "Argentina 3 x 3 França (final da Copa 2022)": 3869685,
    "Espanha 2 x 1 Inglaterra (final da Euro 2024)": 3943043,
}


@st.cache_data(show_spinner="Baixando dados do StatsBomb...")
def load_match(match_id: int) -> dict:
    return get_match_data(match_id)


# ---------- Barra lateral: seleção da partida ----------

st.sidebar.title("⚽ Futebol Analytics")
example = st.sidebar.selectbox("Partida de exemplo", list(EXAMPLE_MATCHES))
match_id = st.sidebar.number_input("ou digite o ID da partida", min_value=1, step=1,
                                   value=EXAMPLE_MATCHES[example])

try:
    data = load_match(int(match_id))
except MatchNotFoundError as error:
    st.error(str(error))
    st.stop()

key = extract_key_events(data["events"])
names = display_names(data["lineups"])
home, away = key["teams"]

# ---------- Placar ----------

st.title(f"{home} {key['score'][home]} x {key['score'][away]} {away}")
if key["penalty_shootout"]:
    pens = key["penalty_shootout"]
    st.caption(f"Pênaltis: {home} {pens[home]} x {pens[away]} {away}")

tab_events, tab_player = st.tabs(["📋 Eventos principais", "👤 Perfil de jogador"])

# ---------- Eventos principais ----------

with tab_events:
    col_goals, col_cards = st.columns(2)

    with col_goals:
        st.subheader("Gols")
        if key["goals"]:
            st.dataframe(
                pd.DataFrame([
                    {"Minuto": f"{g['minute']}'", "Time": g["team"], "Autor": names.get(g["player"], g["player"]),
                     "Assistência": names.get(g["assist"], g["assist"]) or "-"}
                    for g in key["goals"]
                ]),
                hide_index=True, width="stretch",
            )
        else:
            st.info("Partida sem gols.")

    with col_cards:
        st.subheader("Cartões")
        if key["cards"]:
            st.dataframe(
                pd.DataFrame([
                    {"Minuto": f"{c['minute']}'", "Time": c["team"], "Jogador": names.get(c["player"], c["player"]),
                     "Cartão": "🟥" if "Red" in c["card"] else "🟨"}
                    for c in key["cards"]
                ]),
                hide_index=True, width="stretch",
            )
        else:
            st.info("Nenhum cartão.")

# ---------- Perfil de jogador ----------

with tab_player:
    players = [p for p in list_players(data["lineups"]) if p["played"]]
    labels = {f"{p['nickname'] or p['name']} ({p['team']})": p["name"] for p in players}
    choice = st.selectbox("Jogador", list(labels))
    profile = get_player_profile(data, labels[choice])

    st.subheader(f"#{profile['jersey_number']} {profile['nickname'] or profile['name']}")
    st.caption(f"{profile['name']} · {profile['team']} · {profile['minutes_played']} minutos jogados")

    s = profile["stats"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Passes", s["passes"])
    c2.metric("Precisão de passe", f"{s['pass_accuracy']}%")
    c3.metric("Finalizações", s["shots"])
    c4.metric("No alvo", s["shots_on_target"])

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Gols", s["goals"])
    c2.metric("Assistências", s["assists"])
    c3.metric("Desarmes", s["tackles"])
    c4.metric("Minutos", profile["minutes_played"])

    with st.expander("Todas as estatísticas (JSON)"):
        st.json(profile)
