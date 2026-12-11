"""Interface Streamlit: assistente de análise pós-jogo.

Para rodar, na raiz do projeto:  streamlit run app/streamlit_app/Home.py
"""

import sys
from pathlib import Path

# Permite importar o pacote "app" quando o Streamlit roda este arquivo diretamente.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import altair as alt  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app.agent.agent import ask, build_agent  # noqa: E402
from app.agent.tools import EVENT_TYPES, compare_players, players_stats_table, query_events  # noqa: E402
from app.core.catalog import list_competitions, list_matches  # noqa: E402
from app.core.events import extract_key_events, extract_timeline  # noqa: E402
from app.core.player_stats import get_player_profile, list_players  # noqa: E402
from app.core.statsbomb_client import MatchNotFoundError, get_match_data  # noqa: E402
from app.core.team_stats import compute_team_stats, display_names  # noqa: E402
from app.llm.client import LLMConfigError  # noqa: E402
from app.llm.narrator import narrate_match  # noqa: E402
from app.llm.summarizer import summarize_match  # noqa: E402

st.set_page_config(page_title="Futebol Analytics", page_icon="⚽", layout="wide")

HOME_COLOR, AWAY_COLOR = "#4C9BE8", "#E8A33D"
DEFAULT_COMPETITION = ("La Liga", "2015/2016")
DEFAULT_MATCH_ID = 266424  # Real Madrid 0 x 4 Barcelona
PERIODS = {1: "1º tempo", 2: "2º tempo", 3: "Prorrogação (1º)", 4: "Prorrogação (2º)", 5: "Pênaltis"}
STYLES = {
    "formal": ("Formal", "Técnico e objetivo, como um locutor sóbrio."),
    "humoristico": ("Humorístico", "Descontraído e criativo, sem mudar os fatos."),
    "tecnico": ("Técnico", "Análise detalhada, usando as estatísticas do jogo."),
}

st.markdown(
    """
    <style>
    .block-container {padding-top: 3.6rem}
    .score-card {border:1px solid rgba(255,255,255,.08); border-radius:14px; padding:18px 24px 14px;
                 background:#161B22; margin-bottom:12px}
    .score-meta {text-align:center; color:#8B949E; font-size:.85rem; margin-bottom:6px}
    .score-row {display:grid; grid-template-columns:1fr 120px 1fr; align-items:center; gap:16px}
    .team {font-size:1.5rem; font-weight:600}
    .team.home {text-align:right} .team.away {text-align:left}
    .score {font-size:2.6rem; font-weight:700; letter-spacing:4px; padding:0 8px}
    .scorers {display:grid; grid-template-columns:1fr 120px 1fr; gap:16px; color:#8B949E; font-size:.85rem; margin-top:4px}
    .scorers .home {text-align:right} .pens {text-align:center; color:#2EBD6B; font-size:.9rem; margin-top:6px}
    .stat-row {display:grid; grid-template-columns:56px 1fr 56px; align-items:center; gap:10px; margin:7px 0}
    .stat-label {grid-column:1 / 4; text-align:center; color:#8B949E; font-size:.78rem; margin-bottom:-4px}
    .stat-val {font-weight:600; font-size:.9rem} .stat-val.r {text-align:right}
    .bar {display:flex; height:7px; border-radius:4px; overflow:hidden; background:#30363D}
    .tl-item {display:grid; grid-template-columns:44px 26px 1fr; gap:6px; padding:6px 0;
              border-bottom:1px solid rgba(255,255,255,.06); font-size:.92rem}
    .tl-min {color:#8B949E; text-align:right} .tl-sub {color:#8B949E; font-size:.8rem}
    .tl-period {color:#2EBD6B; font-size:.78rem; margin:10px 0 2px; text-transform:uppercase; letter-spacing:.5px}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- Dados (com cache) ----------

@st.cache_data(show_spinner=False)
def competitions() -> pd.DataFrame:
    return list_competitions()


@st.cache_data(show_spinner=False)
def matches(competition_id: int, season_id: int) -> pd.DataFrame:
    return list_matches(competition_id, season_id)


@st.cache_data(show_spinner="Baixando dados da partida...")
def load_match(match_id: int) -> dict:
    return get_match_data(match_id)


def llm_text(cache_key: tuple, function, *args):
    """Gera o texto uma vez por partida/estilo e guarda na sessão (não gasta cota de novo)."""
    if cache_key not in st.session_state:
        try:
            with st.spinner("A Groq está escrevendo..."):
                st.session_state[cache_key] = function(*args)
        except LLMConfigError:
            st.warning("Configure a GROQ_API_KEY no arquivo .env para gerar textos com o LLM.")
            return None
        except Exception as error:  # limite de uso, rede etc.
            st.error(f"Não foi possível gerar o texto agora. Detalhe: {error}")
            return None
    return st.session_state[cache_key]


# ---------- Barra lateral: seleção da partida ----------

with st.sidebar:
    st.markdown("## ⚽ Futebol Analytics")
    st.caption("Escolha uma partida para analisar.")

    comps = competitions()
    labels = comps["label"].tolist()
    default_label = f"{DEFAULT_COMPETITION[0]} {DEFAULT_COMPETITION[1]}"
    comp_label = st.selectbox("Competição", labels, index=labels.index(default_label) if default_label in labels else 0)
    comp = comps[comps["label"] == comp_label].iloc[0]

    match_list = matches(int(comp["competition_id"]), int(comp["season_id"]))
    match_ids = match_list["match_id"].tolist()
    default_index = match_ids.index(DEFAULT_MATCH_ID) if DEFAULT_MATCH_ID in match_ids else 0
    match_id = st.selectbox("Partida", match_ids, index=default_index,
                            format_func=lambda mid: match_list.loc[match_list["match_id"] == mid, "label"].iloc[0])
    meta = match_list[match_list["match_id"] == match_id].iloc[0].to_dict()

    with st.expander("Buscar por ID"):
        manual_id = st.number_input("ID da partida no StatsBomb", min_value=0, step=1, value=0,
                                    help="Deixe 0 para usar a partida escolhida acima.")
    if manual_id:
        match_id, meta = int(manual_id), {}

    st.divider()
    st.caption("Dados: StatsBomb Open Data · Textos: LLM via Groq")

try:
    data = load_match(int(match_id))
except MatchNotFoundError as error:
    st.error(str(error))
    st.stop()

events, lineups = data["events"], data["lineups"]
key = extract_key_events(events)
names = display_names(lineups)
home, away = key["teams"]


def short(player):
    return names.get(player, player) if player else "-"


# ---------- Placar ----------

def scorers(team):
    goals = [g for g in key["goals"] if g["team"] == team]
    return " · ".join(f"{short(g['player'])} {g['minute']}'" + (" (GC)" if g["own_goal"] else "") for g in goals)


meta_parts = [comp_label if not manual_id else None]
if meta.get("match_date"):
    meta_parts.append(pd.to_datetime(meta["match_date"]).strftime("%d/%m/%Y"))
for field in ("competition_stage", "stadium"):
    if isinstance(meta.get(field), str) and meta[field] != "Regular Season":
        meta_parts.append(meta[field])
pens = key["penalty_shootout"]

st.markdown(
    f"""
    <div class="score-card">
      <div class="score-meta">{" · ".join(p for p in meta_parts if p)}</div>
      <div class="score-row">
        <div class="team home" style="color:{HOME_COLOR}">{home}</div>
        <div class="score">{key['score'][home]} x {key['score'][away]}</div>
        <div class="team away" style="color:{AWAY_COLOR}">{away}</div>
      </div>
      <div class="scorers"><div class="home">{scorers(home)}</div><div></div><div>{scorers(away)}</div></div>
      {f'<div class="pens">Pênaltis: {home} {pens[home]} x {pens[away]} {away}</div>' if pens else ''}
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------- Comparação dos times ----------

team_stats = compute_team_stats(events)
STAT_ROWS = [("possession_pct", "Posse de bola (estimada)", "%"), ("shots", "Finalizações", ""),
             ("shots_on_target", "No alvo", ""), ("xg", "xG (gols esperados)", ""),
             ("passes", "Passes", ""), ("pass_accuracy", "Precisão de passe", "%"),
             ("corners", "Escanteios", ""), ("fouls", "Faltas", "")]


def stat_bar(field, label, unit):
    h, a = team_stats[home][field], team_stats[away][field]
    total = (h + a) or 1
    hp = 100 * h / total
    return (f'<div class="stat-row"><div class="stat-label">{label}</div>'
            f'<div class="stat-val">{h}{unit}</div>'
            f'<div class="bar"><div style="width:{hp}%;background:{HOME_COLOR}"></div>'
            f'<div style="width:{100 - hp}%;background:{AWAY_COLOR}"></div></div>'
            f'<div class="stat-val r">{a}{unit}</div></div>')


with st.expander("📊 Estatísticas dos times", expanded=True):
    left, right = st.columns(2)
    half = len(STAT_ROWS) // 2
    left.markdown("".join(stat_bar(*row) for row in STAT_ROWS[:half]), unsafe_allow_html=True)
    right.markdown("".join(stat_bar(*row) for row in STAT_ROWS[half:]), unsafe_allow_html=True)

tab_summary, tab_narration, tab_players, tab_events, tab_agent = st.tabs(
    ["📝 Resumo", "🎙️ Narração", "👤 Jogadores", "📋 Eventos", "🤖 Assistente"])

# ---------- Aba: Resumo ----------

with tab_summary:
    col_text, col_timeline = st.columns([3, 2], gap="large")

    with col_text:
        st.markdown("#### Resumo da partida")
        st.caption("Gerado pelo LLM (Groq) a partir dos eventos principais.")
        summary_key = ("summary", int(match_id))
        if summary_key in st.session_state or st.button("✨ Gerar resumo", type="primary"):
            text = llm_text(summary_key, summarize_match, data)
            if text:
                with st.container(border=True):
                    st.markdown(text)

    with col_timeline:
        st.markdown("#### Linha do tempo")
        html, current_period = [], None
        for item in extract_timeline(events):
            if item["period"] != current_period:
                current_period = item["period"]
                html.append(f'<div class="tl-period">{PERIODS.get(current_period, "")}</div>')
            if item["kind"] == "goal":
                icon = "⚽"
                score = " x ".join(str(v) for v in item["score_after"].values())
                assist = f'<div class="tl-sub">assistência: {short(item["assist"])}</div>' if item["assist"] else ""
                body = f'<b>{short(item["player"])}</b> · {item["team"]} <span class="tl-sub">({score})</span>{assist}'
            elif item["kind"] == "card":
                icon = "🟥" if item["card"] in ("Red Card", "Second Yellow") else "🟨"
                body = f'{short(item["player"])} <span class="tl-sub">· {item["team"]}</span>'
            else:
                icon = "🔁"
                body = (f'<span class="tl-sub">{item["team"]}:</span> ↑ {short(item["player_in"])} '
                        f'<span class="tl-sub">↓ {short(item["player_out"])}</span>')
            html.append(f'<div class="tl-item"><div class="tl-min">{item["minute"]}\'</div><div>{icon}</div>'
                        f'<div>{body}</div></div>')
        st.markdown("".join(html) or "Sem eventos principais.", unsafe_allow_html=True)

# ---------- Aba: Narração ----------

with tab_narration:
    st.markdown("#### Narração personalizada")
    style = st.segmented_control("Estilo", list(STYLES), default="formal",
                                 format_func=lambda s: STYLES[s][0], label_visibility="collapsed") or "formal"
    st.caption(STYLES[style][1])
    narration_key = ("narration", int(match_id), style)
    if narration_key in st.session_state or st.button("🎙️ Gerar narração", type="primary"):
        text = llm_text(narration_key, narrate_match, data, style)
        if text:
            with st.container(border=True):
                st.markdown(text)

# ---------- Aba: Jogadores ----------

with tab_players:
    players = [p for p in list_players(lineups) if p["played"]]
    players.sort(key=lambda p: (p["team"] != home, p["jersey_number"]))
    options = {p["name"]: f"{p['nickname'] or p['name']}  ·  {p['team']}" for p in players}
    # Abre no jogador com mais participação em gols (depois finalizações), em vez do primeiro da lista
    involvement = {p["name"]: get_player_profile(data, p["name"])["stats"] for p in players}
    best = max(players, key=lambda p: (involvement[p["name"]]["goals"] + involvement[p["name"]]["assists"],
                                       involvement[p["name"]]["shots"]))
    default_player = players.index(best)
    chosen = st.selectbox("Jogador", list(options), index=default_player, format_func=options.get)
    profile = get_player_profile(data, chosen)
    s = profile["stats"]
    color = HOME_COLOR if profile["team"] == home else AWAY_COLOR

    col_profile, col_chart = st.columns([2, 3], gap="large")
    with col_profile:
        st.markdown(f"<h3 style='margin-bottom:0'><span style='color:{color}'>#{profile['jersey_number']}</span> "
                    f"{profile['nickname'] or profile['name']}</h3>", unsafe_allow_html=True)
        st.caption(f"{profile['name']} · {profile['team']} · {profile['minutes_played']} minutos em campo")
        for row in ([("Gols", s["goals"]), ("Assistências", s["assists"]), ("Finalizações", s["shots"])],
                    [("Passes", s["passes"]), ("Precisão", f"{s['pass_accuracy']}%"), ("Passes decisivos", s["key_passes"])],
                    [("Desarmes", s["tackles"]), ("Interceptações", s["interceptions"]), ("Dribles", s["dribbles"])]):
            for column, (label, value) in zip(st.columns(3), row):
                column.metric(label, value)

    with col_chart:
        st.markdown("##### Comparado à média do time")
        table = players_stats_table(data)
        team_avg = table[table["time"] == profile["team"]].mean(numeric_only=True)
        chart_stats = {"passes_decisivos": "Passes decisivos", "finalizacoes": "Finalizações",
                       "dribles": "Dribles", "desarmes": "Desarmes", "interceptacoes": "Interceptações",
                       "faltas": "Faltas"}
        player_row = table[table["nome_completo"] == profile["name"]].iloc[0]
        chart_data = pd.DataFrame(
            [{"Estatística": label, "Quem": "Jogador", "Valor": float(player_row[k])} for k, label in chart_stats.items()]
            + [{"Estatística": label, "Quem": "Média do time", "Valor": round(float(team_avg[k]), 1)}
               for k, label in chart_stats.items()]
        )
        chart = (
            alt.Chart(chart_data)
            .mark_bar(cornerRadiusEnd=3)
            .encode(
                y=alt.Y("Estatística:N", sort=list(chart_stats.values()), title=None),
                yOffset=alt.YOffset("Quem:N", sort=["Jogador", "Média do time"]),
                x=alt.X("Valor:Q", title=None),
                color=alt.Color("Quem:N", scale=alt.Scale(domain=["Jogador", "Média do time"],
                                                           range=[color, "#484F58"]),
                                legend=alt.Legend(orient="bottom", title=None)),
                tooltip=["Estatística", "Quem", "Valor"],
            )
            .properties(height=320)
        )
        st.altair_chart(chart, width="stretch")

    # ---------- Comparação direta entre dois jogadores ----------

    st.divider()
    st.markdown("#### Comparação direta")
    others = [name for name in options if name != chosen]
    # Abre contra o destaque do outro time (participação em gols, depois passes)
    team_of = {p["name"]: p["team"] for p in players}
    rivals = [n for n in others if team_of[n] != profile["team"]] or others
    best_rival = max(rivals, key=lambda n: (involvement[n]["goals"] + involvement[n]["assists"],
                                            involvement[n]["passes"]))
    rival_default = others.index(best_rival)
    rival = st.selectbox("Comparar com", others, index=rival_default, format_func=options.get)
    comparison = compare_players(data, chosen, rival)
    (name_a, stats_a), (name_b, stats_b) = comparison.items()
    color_a = HOME_COLOR if stats_a["time"] == home else AWAY_COLOR
    color_b = HOME_COLOR if stats_b["time"] == home else AWAY_COLOR
    if color_a == color_b:  # mesmo time: diferencia o segundo jogador
        color_b = "#B392F0"

    compare_stats = {"gols": "Gols", "assistencias": "Assistências", "finalizacoes": "Finalizações",
                     "finalizacoes_no_alvo": "No alvo", "xg": "xG", "passes": "Passes",
                     "precisao_de_passe": "Precisão de passe (%)", "passes_decisivos": "Passes decisivos",
                     "dribles": "Dribles", "desarmes": "Desarmes", "interceptacoes": "Interceptações",
                     "faltas": "Faltas"}
    col_table, col_bars = st.columns([2, 3], gap="large")
    with col_table:
        rows = []
        for key_stat, label in compare_stats.items():
            a, b = stats_a[key_stat], stats_b[key_stat]
            better_low = key_stat == "faltas"  # menos faltas é melhor
            win_a = (a < b) if better_low else (a > b)
            win_b = (b < a) if better_low else (b > a)
            rows.append(f"| {'**' + str(a) + '**' if win_a else a} | {label} | {'**' + str(b) + '**' if win_b else b} |")
        st.markdown(f"| <span style='color:{color_a}'>{name_a}</span> | | <span style='color:{color_b}'>{name_b}</span> |\n"
                    "|:---:|:---:|:---:|\n" + "\n".join(rows), unsafe_allow_html=True)
        st.caption("Em negrito: quem levou vantagem em cada estatística.")
    with col_bars:
        bar_stats = ["finalizacoes", "passes_decisivos", "dribles", "desarmes", "interceptacoes", "faltas"]
        bars = pd.DataFrame([{"Estatística": compare_stats[k], "Jogador": n, "Valor": s[k]}
                             for k in bar_stats for n, s in ((name_a, stats_a), (name_b, stats_b))])
        st.altair_chart(
            alt.Chart(bars).mark_bar(cornerRadiusEnd=3).encode(
                y=alt.Y("Estatística:N", sort=[compare_stats[k] for k in bar_stats], title=None),
                yOffset=alt.YOffset("Jogador:N", sort=[name_a, name_b]),
                x=alt.X("Valor:Q", title=None),
                color=alt.Color("Jogador:N", scale=alt.Scale(domain=[name_a, name_b], range=[color_a, color_b]),
                                legend=alt.Legend(orient="bottom", title=None)),
                tooltip=["Jogador", "Estatística", "Valor"],
            ).properties(height=300),
            width="stretch",
        )

# ---------- Aba: Eventos (com filtros) ----------

EVENT_LABELS = {"gol": "⚽ Gols", "cartao": "🟨 Cartões", "finalizacao": "🎯 Finalizações", "assistencia": "🅰️ Assistências",
                "substituicao": "🔁 Substituições", "falta": "Faltas", "desarme": "Desarmes",
                "interceptacao": "Interceptações", "drible": "Dribles", "impedimento": "Impedimentos", "passe": "Passes"}
DETAILS = {"Goal": "Gol", "Saved": "Defendida", "Saved To Post": "Defendida (trave)", "Off T": "Para fora",
           "Blocked": "Bloqueada", "Post": "Trave", "Wayward": "Sem direção", "Saved Off Target": "Defendida (fora)",
           "Yellow Card": "Amarelo", "Second Yellow": "Segundo amarelo", "Red Card": "Vermelho",
           "Incomplete": "Errado", "Out": "Saiu", "Unknown": "Desconhecido", "Pass Offside": "Impedimento",
           "Injury Clearance": "Bola fora (lesão)", "Won": "Ganhou", "Lost In Play": "Perdeu", "Lost Out": "Perdeu",
           "Success In Play": "Ganhou", "Success Out": "Ganhou"}

with tab_events:
    st.markdown("#### Explorar eventos")
    f1, f2, f3, f4 = st.columns([3, 2, 2, 3])
    chosen_types = f1.multiselect("Tipo de evento", list(EVENT_LABELS), default=["gol", "cartao"],
                                  format_func=EVENT_LABELS.get)
    team_filter = f2.selectbox("Time", ["Todos", home, away])
    periods_in_match = sorted(p for p in events["period"].unique() if p < 5)
    period_filter = f3.selectbox("Tempo", ["Todos"] + periods_in_match,
                                 format_func=lambda p: p if p == "Todos" else PERIODS[p])
    player_options = ["Todos"] + [p["name"] for p in players]
    player_filter = f4.selectbox("Jogador", player_options,
                                 format_func=lambda n: n if n == "Todos" else options[n])

    rows = []
    for event_type in chosen_types or list(EVENT_LABELS):
        for row in query_events(data, event_type=event_type,
                                team=None if team_filter == "Todos" else team_filter,
                                player=None if player_filter == "Todos" else player_filter,
                                period=None if period_filter == "Todos" else period_filter, limit=10_000):
            rows.append({"Minuto": row["minuto"], "Tempo": PERIODS[row["tempo"]], "Tipo": EVENT_LABELS[event_type],
                         "Time": row["time"], "Jogador": row["jogador"] or "-",
                         "Detalhe": DETAILS.get(row["detalhe"], row["detalhe"]) if row["detalhe"] else "-"})

    if rows:
        table = pd.DataFrame(rows).sort_values(["Minuto"]).reset_index(drop=True)
        counts = table.groupby(["Tipo", "Time"]).size().unstack(fill_value=0)
        summary = " · ".join(f"{tipo}: " + " x ".join(f"{counts.loc[tipo].get(t, 0)}" for t in (home, away))
                             for tipo in counts.index)
        st.caption(f"{len(table)} eventos encontrados  ·  {home} x {away} → {summary}")
        st.dataframe(table, hide_index=True, width="stretch", height=min(38 * (len(table) + 1), 520))
    else:
        st.info("Nenhum evento com esses filtros.")

# ---------- Aba: Assistente (agente ReAct) ----------

def _best_of(team):
    team_players = [p for p in players if p["team"] == team]
    pick = max(team_players, key=lambda p: (involvement[p["name"]]["goals"] + involvement[p["name"]]["assists"],
                                            involvement[p["name"]]["passes"]))
    return pick["nickname"] or pick["name"]


SUGGESTIONS = ["Quem deu mais passes na partida?", "Qual jogador teve mais finalizações no primeiro tempo?",
               f"Compare {_best_of(home)} e {_best_of(away)}", "Quantas faltas cada time cometeu no segundo tempo?"]

with tab_agent:
    st.markdown("#### Pergunte sobre a partida")
    st.caption("Um agente ReAct (LangChain + Groq) escolhe as ferramentas certas, consulta os dados e responde.")

    chat_key, agent_key = ("chat", int(match_id)), ("agent", int(match_id))
    history = st.session_state.setdefault(chat_key, [])

    def run_question(question):
        if agent_key not in st.session_state:
            st.session_state[agent_key] = build_agent(data)
        previous = [{"role": m["role"], "content": m["content"]} for m in history]
        result = ask(st.session_state[agent_key], question, previous)
        history.append({"role": "user", "content": question})
        history.append({"role": "assistant", "content": result["answer"], "steps": result["steps"]})

    pills_key, pending_key = f"pills_{match_id}", f"pending_{match_id}"

    def on_suggestion():
        # Guarda a sugestão clicada e limpa a seleção, para a pergunta não se repetir a cada recarga.
        st.session_state[pending_key] = st.session_state[pills_key]
        st.session_state[pills_key] = None

    st.pills("Sugestões", SUGGESTIONS, label_visibility="collapsed", key=pills_key, on_change=on_suggestion)
    typed = st.chat_input("Ex.: Quem desarmou mais no segundo tempo?")
    question = typed or st.session_state.pop(pending_key, None)
    if question:
        try:
            with st.spinner("O agente está consultando os dados..."):
                run_question(question)
        except LLMConfigError:
            st.warning("Configure a GROQ_API_KEY no arquivo .env para usar o assistente.")
        except Exception as error:  # limite de uso, rede etc.
            st.error(f"O assistente não conseguiu responder agora. Detalhe: {error}")

    for message in history:
        with st.chat_message(message["role"], avatar="🧑" if message["role"] == "user" else "🤖"):
            st.markdown(message["content"])
            if message.get("steps"):
                with st.expander(f"🔧 Ferramentas usadas ({len(message['steps'])})"):
                    for step in message["steps"]:
                        args = ", ".join(f"{k}={v!r}" for k, v in step["args"].items()) or "sem argumentos"
                        st.markdown(f"**{step['tool']}**({args})")
                        st.code(step["result"][:800] + ("…" if len(step["result"]) > 800 else ""), language="json")
