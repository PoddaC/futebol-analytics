# ⚽ Futebol Analytics

Aplicação de análise de partidas de futebol com dados abertos do [StatsBomb](https://github.com/statsbomb/open-data) e LLMs (Groq).

## Objetivo

Transformar os eventos de uma partida em informação útil e legível:

- **Perfil de jogador:** estatísticas detalhadas de qualquer jogador da partida.
- **Sumarização:** resumo em texto dos principais acontecimentos do jogo.
- **Narração personalizada:** narração da partida nos estilos formal, humorístico ou técnico.

O projeto terá duas versões independentes com as mesmas funcionalidades:

1. **FastAPI + LLM:** uma API REST.
2. **Streamlit + LangChain:** interface interativa com um agente ReAct.

> 🚧 Em desenvolvimento. Concluído até agora: integração com o StatsBomb, extração de eventos e perfil de jogador.

## Estrutura

```
app/
├── core/                 # lógica compartilhada pelas duas versões
│   ├── statsbomb_client.py   # busca os dados brutos de uma partida
│   ├── events.py             # gols, assistências, cartões, substituições
│   └── player_stats.py       # perfil e estatísticas de jogadores
docs/                     # exemplos de saída
tests/                    # testes (rodam offline)
```

## Como configurar

Requer Python 3.10 ou superior.

```bash
git clone <url-do-repositorio>
cd futebol-analytics

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
cp .env.example .env             # depois coloque sua GROQ_API_KEY no .env
```

Para rodar os testes:

```bash
pytest
```

## Exemplos

Os exemplos usam a final da Copa do Mundo de 2022 (Argentina x França, `match_id=3869685`).

### Dados brutos de uma partida

```python
from app.core.statsbomb_client import get_match_data

data = get_match_data(3869685)
data["events"].shape   # (4407, 94): um evento por linha
data["lineups"].keys() # dict_keys(['Argentina', 'France'])
```

### Eventos principais

```python
from app.core.events import extract_key_events

key = extract_key_events(data["events"])
key["score"]             # {'Argentina': 3, 'France': 3}
key["penalty_shootout"]  # {'Argentina': 4, 'France': 2}
key["goals"][1]
# {'minute': 36, 'period': 1, 'team': 'Argentina',
#  'player': 'Ángel Fabián Di María Hernández', 'assist': 'Alexis Mac Allister',
#  'type': 'Open Play', 'own_goal': False}
```

### Perfil de jogador

A busca aceita nome ou apelido, parcial e sem acento (`"messi"`, `"mbappe"`, `"di maria"`).

```python
from app.core.player_stats import get_player_profile

get_player_profile(data, "messi")
```

```json
{
  "name": "Lionel Andrés Messi Cuccittini",
  "nickname": "Lionel Messi",
  "team": "Argentina",
  "jersey_number": 10,
  "minutes_played": 124,
  "stats": {
    "passes": 60, "passes_completed": 49, "pass_accuracy": 81.7,
    "key_passes": 2, "assists": 0,
    "shots": 5, "shots_on_target": 4, "goals": 2, "xg": 1.46,
    "tackles": 2, "interceptions": 0, "dribbles": 3, "fouls_committed": 2
  }
}
```

## Notas sobre os dados

- O período 5 do StatsBomb é a disputa de pênaltis. Ele fica fora do placar e das estatísticas, e aparece separado em `penalty_shootout`.
- **Desarmes** são eventos `Duel` com `duel_type == "Tackle"`.
- **Minutos jogados** são calculados a partir das posições do jogador na escalação (`sb.lineups`).
- O minuto exibido é o da transmissão: o StatsBomb conta a partir de 0, então somamos 1.
