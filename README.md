# ⚽ Futebol Analytics

Aplicação de análise de partidas de futebol com dados abertos do [StatsBomb](https://github.com/statsbomb/open-data) e LLMs (Groq).

## Objetivo

Transformar os eventos de uma partida em informação útil e legível:

- **Perfil de jogador:** estatísticas detalhadas de qualquer jogador da partida.
- **Sumarização:** resumo em texto dos principais acontecimentos do jogo, gerado por LLM.
- **Narração personalizada:** narração da partida nos estilos formal, humorístico ou técnico.

O projeto terá duas versões independentes com as mesmas funcionalidades:

1. **FastAPI + LLM:** uma API REST. ✅
2. **Streamlit + LangChain:** interface interativa com um agente ReAct. 🚧 Versão inicial pronta; agente em desenvolvimento.

## Estrutura

```
app/
├── core/                     # dados e estatísticas (compartilhado pelas duas versões)
│   ├── statsbomb_client.py   # busca os dados brutos de uma partida
│   ├── events.py             # gols, assistências, cartões, substituições
│   ├── player_stats.py       # perfil e estatísticas de jogadores
│   ├── team_stats.py         # estatísticas por time
│   └── catalog.py            # competições e partidas disponíveis
├── agent/
│   └── tools.py              # consultas usadas pelo agente: ranking, comparação, eventos
├── llm/                      # integração com o LLM (Groq)
│   ├── client.py             # chamada à API da Groq
│   ├── context.py            # resumo compacto da partida enviado ao modelo
│   ├── prompts.py            # prompts e estilos de narração
│   ├── summarizer.py         # sumarização
│   └── narrator.py           # narração personalizada
├── api/                      # versão FastAPI
│   ├── schemas.py            # modelos Pydantic (entrada e saída)
│   └── main.py               # endpoints
└── streamlit_app/            # versão Streamlit
    └── Home.py               # interface
.streamlit/config.toml        # tema da interface
docs/exemplos.md              # saídas reais (sumarização, narrações, perfil)
scripts/gerar_exemplos.py     # gera o docs/exemplos.md
tests/                        # testes (rodam offline, sem gastar tokens)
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

No arquivo `.env`, coloque sua chave:

```
GROQ_API_KEY=gsk_...
GROQ_MODEL=openai/gpt-oss-120b
```

Para rodar os testes:

```bash
pytest
```

## API (FastAPI)

```bash
uvicorn app.api.main:app --reload
```

Abra **http://127.0.0.1:8000/docs** para testar os endpoints pelo navegador.

| Método | Endpoint | Entrada | Retorna |
|---|---|---|---|
| POST | `/match_summary` | `match_id` | Placar, gols, cartões e resumo gerado pelo LLM |
| POST | `/player_profile` | `match_id`, `player_name` | Perfil e estatísticas do jogador |
| POST | `/narration` | `match_id`, `style` (`formal`, `humoristico`, `tecnico`) | Narração da partida |
| GET | `/players` | `match_id` | Lista de jogadores da partida |

As entradas e saídas são validadas com Pydantic. Um estilo inválido, por exemplo, retorna erro 422.

### Exemplo: perfil de jogador

Os exemplos usam o clássico **Real Madrid 0 x 4 Barcelona** (La Liga 2015/16, `match_id=266424`).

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

### Exemplo: sumarização

```bash
curl -X POST http://127.0.0.1:8000/match_summary \
  -H "Content-Type: application/json" \
  -d '{"match_id": 266424}'
```

A resposta traz o placar, os gols (com assistência), os cartões e o campo `summary` com o texto do LLM. Exemplos reais de sumarização e das três narrações estão em [`docs/exemplos.md`](docs/exemplos.md).

## Interface (Streamlit)

```bash
streamlit run app/streamlit_app/Home.py
```

Abre no navegador (http://localhost:8501). A ideia é ser um **assistente de análise pós-jogo**: escolher uma partida e entender, em poucos segundos, o que aconteceu, como aconteceu e quem fez a diferença.

- **Barra lateral:** escolha a competição e a partida (ou digite um ID do StatsBomb em "Buscar por ID").
- **Placar:** resultado, autores dos gols, data, fase e estádio.
- **Estatísticas dos times:** posse, finalizações, xG, passes, escanteios e faltas lado a lado.
- **Resumo:** texto gerado pela Groq (sob demanda, para não gastar cota) e linha do tempo com gols, cartões e substituições.
- **Narração:** escolha o estilo (formal, humorístico ou técnico) e gere a narração.
- **Jogadores:** perfil de qualquer jogador que entrou em campo, comparado à média do time.

## Usando direto no Python

```python
from app.core.statsbomb_client import get_match_data
from app.core.events import extract_key_events
from app.core.player_stats import get_player_profile
from app.llm.summarizer import summarize_match
from app.llm.narrator import narrate_match

data = get_match_data(266424)
extract_key_events(data["events"])["score"]  # {'Real Madrid': 0, 'Barcelona': 4}
get_player_profile(data, "suarez")
summarize_match(data)
narrate_match(data, style="humoristico")
```

## Como o LLM é usado

O modelo não recebe os milhares de eventos brutos da partida. `app/llm/context.py` monta um resumo compacto: placar final e do intervalo, uma **linha do tempo única em ordem cronológica** (gols com assistência, parte do corpo e placar parcial; cartões com o tipo exato; substituições) e as estatísticas dos times, com os nomes conhecidos dos jogadores ("Neymar" em vez de "Neymar da Silva Santos Junior"). Isso economiza tokens e diminui a chance de o modelo inventar ou embaralhar lances. Os prompts proíbem citar qualquer coisa que não esteja nos dados (estádio, tipo de jogada, segundo amarelo etc.).

## Notas sobre os dados

- O período 5 do StatsBomb é a disputa de pênaltis. Ele fica fora do placar e das estatísticas, e aparece separado em `penalty_shootout`.
- **Desarmes** são eventos `Duel` com `duel_type == "Tackle"`.
- **Minutos jogados** são calculados a partir das posições do jogador na escalação (`sb.lineups`).
- **Posse de bola** é estimada pela proporção de passes de cada time.
- O minuto exibido é o da transmissão: o StatsBomb conta a partir de 0, então somamos 1.
