# ⚽ Futebol Analytics

Assistente de análise pós-jogo com dados abertos do [StatsBomb](https://github.com/statsbomb/open-data) e LLM (Groq).

## Descrição e objetivo

Uma partida de futebol no StatsBomb tem milhares de eventos (passes, chutes, desarmes...). O objetivo do projeto é transformar esses dados em algo que uma pessoa entende em poucos segundos:

- **O que aconteceu:** placar, resumo escrito pelo LLM e linha do tempo.
- **Como aconteceu:** narração no estilo escolhido (formal, humorístico ou técnico) e eventos filtráveis.
- **Quem fez a diferença:** perfil de jogador, comparação entre dois jogadores e perguntas livres a um agente ("Quem deu mais passes?").

O projeto tem duas versões **independentes** que cobrem as mesmas funcionalidades:

1. **FastAPI + LLM:** API REST para outros sistemas consumirem.
2. **Streamlit + LangChain:** interface interativa com um agente ReAct.

As duas usam o mesmo núcleo (`app/core`, `app/llm`, `app/agent`), mas uma não depende da outra.

## Estrutura

```
app/
├── core/                     # dados e estatísticas (StatsBomb)
│   ├── statsbomb_client.py   # busca os dados brutos de uma partida pelo ID
│   ├── catalog.py            # competições e partidas disponíveis
│   ├── events.py             # gols, assistências, cartões, substituições, linha do tempo
│   ├── player_stats.py       # perfil e estatísticas de jogadores
│   └── team_stats.py         # estatísticas por time
├── llm/                      # LLM (Groq)
│   ├── client.py             # chamada à API da Groq
│   ├── context.py            # resumo compacto da partida enviado ao modelo
│   ├── prompts.py            # prompts e estilos de narração
│   ├── summarizer.py         # sumarização
│   └── narrator.py           # narração personalizada
├── agent/                    # agente ReAct (LangChain)
│   ├── tools.py              # consultas: ranking, comparação, eventos
│   └── agent.py              # ferramentas LangChain + agente
├── api/                      # versão FastAPI
│   ├── schemas.py            # modelos Pydantic (entrada e saída)
│   └── main.py               # endpoints
└── streamlit_app/
    └── Home.py               # versão Streamlit
.streamlit/config.toml        # tema da interface
docs/exemplos.md              # saídas reais (LLM, agente, perfis)
scripts/gerar_exemplos.py     # gera o docs/exemplos.md
tests/                        # 31 testes (rodam offline, sem gastar tokens)
```

## Como configurar

Requer Python 3.10 ou superior e uma chave gratuita da [Groq](https://console.groq.com/keys).

```bash
git clone https://github.com/PoddaC/futebol-analytics.git
cd futebol-analytics

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
```

No arquivo `.env`, coloque sua chave (sem aspas):

```
GROQ_API_KEY=gsk_...
GROQ_MODEL=openai/gpt-oss-120b
```

Para ver os modelos disponíveis para a sua chave:

```bash
python -c "from dotenv import load_dotenv; load_dotenv(); from groq import Groq; print(sorted(m.id for m in Groq().models.list().data))"
```

## Como executar

### Interface (Streamlit)

```bash
streamlit run app/streamlit_app/Home.py
```

Abre em http://localhost:8501.

| Área | O que faz |
|---|---|
| Barra lateral | Escolha competição e partida (ou digite o ID em "Buscar por ID") |
| Placar | Resultado, autores dos gols, data, fase e estádio |
| Estatísticas dos times | Posse, finalizações, xG, passes, escanteios e faltas lado a lado |
| 📝 Resumo | Resumo gerado pela Groq e linha do tempo (gols, cartões, substituições) |
| 🎙️ Narração | Narração no estilo formal, humorístico ou técnico |
| 👤 Jogadores | Perfil do jogador, gráfico contra a média do time e comparação direta com outro jogador |
| 📋 Eventos | Tabela de eventos com filtros por tipo, time, tempo e jogador |
| 🤖 Assistente | Chat com o agente ReAct, com sugestões de perguntas e as ferramentas que ele usou |

Os textos do LLM só são gerados quando você clica no botão, para não gastar cota à toa.

### API (FastAPI)

```bash
uvicorn app.api.main:app --reload
```

Documentação interativa em **http://127.0.0.1:8000/docs**.

| Método | Endpoint | Entrada | Retorna |
|---|---|---|---|
| POST | `/match_summary` | `match_id` | Placar, gols, cartões e resumo gerado pelo LLM |
| POST | `/player_profile` | `match_id`, `player_name` | Perfil e estatísticas do jogador |
| POST | `/narration` | `match_id`, `style` (`formal`, `humoristico`, `tecnico`) | Narração da partida |
| POST | `/events` | `match_id` e filtros opcionais `event_type`, `team`, `player_name`, `period` | Eventos filtrados |
| POST | `/compare_players` | `match_id`, `player_a`, `player_b`, `period` (opcional) | Estatísticas dos dois jogadores |
| POST | `/ask` | `match_id`, `question` | Resposta do agente e as ferramentas que ele usou |
| GET | `/players` | `match_id` | Jogadores da partida |

Entradas e saídas são validadas com Pydantic: um estilo ou tipo de evento inválido retorna 422; partida ou jogador inexistente, 404; falta de chave da Groq, 503.

## Exemplos de entrada e saída

Os exemplos usam o clássico **Real Madrid 0 x 4 Barcelona** (La Liga 2015/16, `match_id=266424`). Saídas completas e reais (resumo, as três narrações, comparação e respostas do agente) estão em [`docs/exemplos.md`](docs/exemplos.md).

### Perfil de jogador

```bash
curl -X POST http://127.0.0.1:8000/player_profile \
  -H "Content-Type: application/json" \
  -d '{"match_id": 266424, "player_name": "neymar"}'
```

```json
{
  "match_id": 266424,
  "name": "Neymar da Silva Santos Junior",
  "nickname": "Neymar",
  "team": "Barcelona",
  "jersey_number": 11,
  "minutes_played": 92,
  "stats": {
    "passes": 59, "passes_completed": 52, "pass_accuracy": 88.1,
    "key_passes": 4, "assists": 1,
    "shots": 4, "shots_on_target": 3, "goals": 1, "xg": 0.37,
    "tackles": 0, "interceptions": 1, "dribbles": 5, "fouls_committed": 2
  }
}
```

A busca aceita nome ou apelido, parcial e sem acento (`"neymar"`, `"suarez"`, `"iniesta"`).

### Eventos filtrados

```bash
curl -X POST http://127.0.0.1:8000/events \
  -H "Content-Type: application/json" \
  -d '{"match_id": 266424, "event_type": "finalizacao", "player_name": "neymar", "period": 1}'
```

```json
{
  "match_id": 266424,
  "total": 3,
  "events": [
    {"minuto": 7,  "tempo": 1, "time": "Barcelona", "jogador": "Neymar", "tipo": "Shot", "detalhe": "Off T"},
    {"minuto": 24, "tempo": 1, "time": "Barcelona", "jogador": "Neymar", "tipo": "Shot", "detalhe": "Saved"},
    {"minuto": 39, "tempo": 1, "time": "Barcelona", "jogador": "Neymar", "tipo": "Shot", "detalhe": "Goal"}
  ]
}
```

### Agente

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"match_id": 266424, "question": "Quem deu mais passes na partida?"}'
```

O agente chama a ferramenta `ranking_jogadores(estatistica="passes")`, que devolve Jordi Alba (85), Dani Alves (74) e Toni Kroos (74), e responde em texto. A resposta traz também a lista `steps` com cada ferramenta usada.

### Usando direto no Python

```python
from app.core.statsbomb_client import get_match_data
from app.core.events import extract_key_events
from app.core.player_stats import get_player_profile
from app.llm.summarizer import summarize_match
from app.llm.narrator import narrate_match
from app.agent.agent import ask, build_agent

data = get_match_data(266424)
extract_key_events(data["events"])["score"]   # {'Real Madrid': 0, 'Barcelona': 4}
get_player_profile(data, "suarez")
summarize_match(data)
narrate_match(data, style="humoristico")
ask(build_agent(data), "Qual jogador teve mais finalizações no primeiro tempo?")
```

Para regenerar o `docs/exemplos.md` com a sua chave: `python scripts/gerar_exemplos.py`.

## Como o LLM é usado

O modelo não recebe os milhares de eventos brutos. `app/llm/context.py` monta um resumo compacto com o placar final e do intervalo, uma **linha do tempo única em ordem cronológica** e as estatísticas dos times. A linha do tempo traz gols com assistência, parte do corpo e placar parcial, cartões com o tipo exato e substituições. Os jogadores aparecem pelo nome conhecido ("Neymar" em vez de "Neymar da Silva Santos Junior"). Isso economiza tokens e reduz a chance de o modelo inventar ou embaralhar fatos. Os prompts proíbem citar o que não está nos dados (estádio, tipo de jogada, segundo amarelo etc.).

Com modelos `gpt-oss`, o projeto usa raciocínio curto (`reasoning_effort="low"`), porque o raciocínio consome tokens do limite de resposta.

## Agente ReAct

`app/agent/agent.py` cria o agente com `langchain.agents.create_agent` e o modelo da Groq (`langchain-groq`). O ciclo é o do ReAct: o modelo **raciocina**, escolhe uma **ferramenta**, recebe a **observação** e repete até conseguir responder.

| Ferramenta | Para quê |
|---|---|
| `info_partida` | Placar, intervalo, pênaltis e linha do tempo |
| `estatisticas_dos_times` | Posse, finalizações, xG, passes etc. de cada time |
| `ranking_jogadores` | "Quem deu mais passes?", "Quem finalizou mais no 1º tempo?" |
| `comparar_jogadores` | Estatísticas de dois jogadores lado a lado |
| `consultar_eventos` | Eventos por tipo, time, jogador e tempo |
| `contar_eventos` | Quantos eventos de um tipo cada time teve |

Os argumentos são validados: a estatística e o tipo de evento são listas fechadas, enviadas ao modelo no esquema da ferramenta. Quando um argumento é inválido, a ferramenta devolve o erro para o agente corrigir e tentar de novo.

## Testes

```bash
pytest
```

Os 31 testes rodam offline: o StatsBomb é substituído por uma partida fictícia, e a Groq e o agente, por modelos falsos com respostas definidas. Assim os testes não gastam tokens e cobrem o ciclo do agente (pergunta → ferramenta → observação → resposta).

## Onde está cada etapa do enunciado

| Etapa | Onde |
|---|---|
| 1. Ambiente e StatsBombPy | `requirements.txt`, `app/core/statsbomb_client.py` (`get_match_data`) |
| 2. Organização e GitHub | Estrutura acima, este README, histórico de commits |
| 3. Sumarização com LLM | `app/core/events.py` (eventos) + `app/llm/summarizer.py` |
| 4. Perfil de jogador | `app/core/player_stats.py` (`get_player_profile`, JSON) |
| 5. API FastAPI + Pydantic | `app/api/main.py`, `app/api/schemas.py` |
| 6. Narração personalizada | `app/llm/narrator.py`, `app/llm/prompts.py` |
| 7. Interface Streamlit | `app/streamlit_app/Home.py` |
| 8. Agente ReAct | `app/agent/agent.py`, `app/agent/tools.py`, aba 🤖 Assistente, `/ask` |
| 9. Interface avançada | Abas 📋 Eventos (filtros) e 👤 Jogadores (gráficos e comparação) |
| 10. Integração completa | Seleção → resumo/narração → perfis, nas duas versões |

## Notas sobre os dados

- Competições disponíveis: as dos dados abertos do StatsBomb (ex.: La Liga 2015/16, Copa do Mundo 2022, Euro 2024, Copa América 2024).
- O período 5 do StatsBomb é a disputa de pênaltis. Ele fica fora do placar e das estatísticas, e aparece separado em `penalty_shootout`.
- **Desarmes** são eventos `Duel` com `duel_type == "Tackle"`.
- **Minutos jogados** são calculados a partir das posições do jogador na escalação (`sb.lineups`).
- **Posse de bola** é estimada pela proporção de passes de cada time.
- O minuto exibido é o da transmissão: o StatsBomb conta a partir de 0, então somamos 1.
