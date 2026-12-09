# Exemplos de saída

Gerado por `scripts/gerar_exemplos.py` em 08/12/2026 com o modelo `openai/gpt-oss-120b`.

Partida: **Real Madrid 0 x 4 Barcelona** (`match_id=266424`)

## Eventos principais

```json
{
  "score": {
    "Real Madrid": 0,
    "Barcelona": 4
  },
  "goals": [
    {
      "minute": 11,
      "period": 1,
      "team": "Barcelona",
      "player": "Luis Alberto Suárez Díaz",
      "assist": "Sergi Roberto Carnicer",
      "type": "Open Play",
      "own_goal": false
    },
    {
      "minute": 39,
      "period": 1,
      "team": "Barcelona",
      "player": "Neymar da Silva Santos Junior",
      "assist": "Andrés Iniesta Luján",
      "type": "Open Play",
      "own_goal": false
    },
    {
      "minute": 53,
      "period": 2,
      "team": "Barcelona",
      "player": "Andrés Iniesta Luján",
      "assist": "Neymar da Silva Santos Junior",
      "type": "Open Play",
      "own_goal": false
    },
    {
      "minute": 74,
      "period": 2,
      "team": "Barcelona",
      "player": "Luis Alberto Suárez Díaz",
      "assist": "Jordi Alba Ramos",
      "type": "Open Play",
      "own_goal": false
    }
  ],
  "cards": [
    {
      "minute": 23,
      "period": 1,
      "team": "Real Madrid",
      "player": "James David Rodríguez Rubio",
      "card": "Yellow Card"
    },
    {
      "minute": 30,
      "period": 1,
      "team": "Barcelona",
      "player": "Daniel Alves da Silva",
      "card": "Yellow Card"
    },
    {
      "minute": 50,
      "period": 2,
      "team": "Real Madrid",
      "player": "Sergio Ramos García",
      "card": "Yellow Card"
    },
    {
      "minute": 83,
      "period": 2,
      "team": "Real Madrid",
      "player": "Daniel Carvajal Ramos",
      "card": "Yellow Card"
    },
    {
      "minute": 84,
      "period": 2,
      "team": "Real Madrid",
      "player": "Francisco Román Alarcón Suárez",
      "card": "Red Card"
    },
    {
      "minute": 92,
      "period": 2,
      "team": "Barcelona",
      "player": "Sergio Busquets i Burgos",
      "card": "Yellow Card"
    }
  ]
}
```

## Perfil de jogador (Neymar)

```json
{
  "name": "Neymar da Silva Santos Junior",
  "nickname": "Neymar",
  "team": "Barcelona",
  "jersey_number": 11,
  "minutes_played": 92,
  "stats": {
    "passes": 59,
    "passes_completed": 52,
    "pass_accuracy": 88.1,
    "key_passes": 4,
    "assists": 1,
    "shots": 4,
    "shots_on_target": 3,
    "goals": 1,
    "xg": 0.37,
    "tackles": 0,
    "interceptions": 1,
    "dribbles": 5,
    "fouls_committed": 2
  }
}
```

## Sumarização (LLM)

O Barcelona venceu o Real Madrid por 4 a 0. Os gols foram marcados por Luis Suárez (11′, assistência de Sergi Roberto) e Neymar (39′, assistência de Andrés Iniesta) no primeiro tempo, e por Andrés Iniesta (53′, assistência de Neymar) e Luis Suárez novamente (74′, assistência de Jordi Alba) no segundo tempo.

Entre os cartões, o Real Madrid recebeu quatro amarelos (James Rodríguez, Sergio Ramos, Daniel Carvajal) e um vermelho para Isco aos 84 minutos. O Barcelona teve dois amarelos (Dani Alves e Sergio Busquets).

## Narração: formal

No início do primeiro tempo, o Barcelona abriu o placar aos 11 minutos, com Luis Suárez finalizando a assistência de Sergi Roberto em jogada de ataque aberto. Pouco depois, aos 39 minutos, Neymar ampliou a vantagem ao concluir o passe de Andrés Iniesta, também em situação de jogada coletiva. O Real Madrid recebeu o primeiro cartão amarelo aos 23 minutos, quando James Rodríguez foi advertido por falta.

No intervalo, o técnico catalão realizou a primeira troca: Javier Mascherano saiu aos 28 minutos e foi substituído por Jérémy Mathieu. No segundo tempo, o Barcelona manteve o domínio e, aos 53 minutos, Andrés Iniesta marcou o terceiro gol da partida, cobrindo a assistência de Neymar. Em seguida, aos 74 minutos, Luis Suárez voltou a balançar as redes, desta vez recebendo o cruzamento de Jordi Alba, completando o placar de 4 a 0.

A partida também foi marcada por intervenções disciplinares. O Real Madrid recebeu cartões amarelos aos 50 minutos (Sergio Ramos) e 83 minutos (Daniel Carvajal). Aos 84 minutos, Isco foi expulso após receber o segundo cartão amarelo, reduzindo a equipe a dez jogadores. O Barcelona teve um amarelo aos 30 minutos (Dani Alves) e outro aos 92 minutos (Sergio Busquets). As substituições adicionais incluíram a entrada de Lionel Messi no lugar de Ivan Rakitić aos 57 minutos, a troca de Marcelo por Daniel Carvajal aos 59 minutos e a saída de Andrés Iniesta por Munir El Haddadi aos 77 minutos.

Em termos de posse de bola, o Barcelona controlou 58 % do jogo, completando 671 passes com 88,1 % de precisão, enquanto o Real Madrid ficou com 42 % de posse, 486 passes e 78,8 % de acerto. O Barcelona registrou 18 finalizações (6 a gol) e um xG de 2,48; o Real Madrid, 13 finalizações (7 a gol) e xG de 1,34. O confronto encerrou-se com o placar definitivo: Real Madrid 0 x 4 Barcelona.

## Narração: humoristico

**Primeiro tempo – o show já começou!**  
Logo aos 11 minutos, o Barcelona abre o placar com um gol de “El Pistolero” Luis Suárez, que recebeu um passe milimétrico de Sergi Roberto. Foi aquele chute que parece ter sido disparado com a força de um foguete da SpaceX – a rede balançou, a arquibancada explodiu e o Real Madrid já começou a sentir a brisa fria da “Barça”. Em seguida, aos 23 minutos, o Real tem a primeira advertência: James Rodríguez leva o cartão amarelo, como se fosse um aviso de que a festa ainda não acabou. Mas o Barcelona não dá trégua: aos 39 minutos, Neymar, com a elegância de um bailarino de tango, finaliza após assistência de Andrés Iniesta, ampliando para 2 a 0. O relógio ainda não chega ao meio‑tempo, mas a torcida já está cantando “¡Barça, Barça!” como se fosse coro de torcida em final de campeonato.

**Intervalo e o drama continua** – o Real Madrid tenta reagir, mas o clima está mais quente no Camp Nou. Na reapresentação, o Barcelona faz sua primeira troca: aos 28 minutos, Javier Mascherano sai e dá lugar a Jérémy Mathieu, quem sabe para reforçar a zaga e evitar que o Real encontre brechas. O Real, por sua vez, ainda sente o peso da pressão e, aos 55 minutos, troca James Rodríguez por Isco, tentando trazer criatividade ao ataque. Pouco depois, aos 57 minutos, o Barcelona surpreende a todos ao colocar Lionel Messi no campo, substituindo Ivan Rakitić – porque quando o jogo aperta, o técnico pensa “por que não colocar a lenda?”.

**Segundo tempo – a festa continua em alta**  
Logo aos 53 minutos, já na primeira metade da segunda etapa, Andrés Iniesta devolve a moeda ao Barcelona: marca o terceiro gol, com assistência de Neymar. É como se o meia fosse um maestro que, além de reger, ainda levasse a batuta para o gol. O Real, já com três cartões amarelos (Sergio Ramos aos 50 minutos) e ainda sem resposta, parece estar jogando um xadrez sem saber as regras. Aos 74 minutos, Suárez volta a fazer o que sabe melhor, fechando a conta com um gol de cabeça após cruzamento de Jordi Alba – o atacante uruguaio tem mais faro que cachorro de caça.

**Desfecho dramático** – o relógio avança e as emoções não diminuem. Aos 83 minutos, Daniel Carvajal recebe o amarelo, e, um minuto depois, Isco vê o vermelho: expulso! O Real Madrid agora tem um homem a menos, e a festa do Barcelona se torna ainda mais clara. Na última jogada, aos 92 minutos, Sergio Busquets é advertido com amarelo, mas já não há mais nada a ser feito. O placar final fecha **Real Madrid 0 x 4 Barcelona**, com o Barcelona dominando a posse (58 % contra 42 %), 671 passes completados com 88,1 % de precisão e um xG de 2,48, enquanto o Real, mesmo com 13 finalizações, não conseguiu balançar as redes. Foi um clássico digno de filme, com gols de letra, cartões que viraram verdadeiros marcos e, claro, a estrela de Messi brilhando ainda que por poucos minutos. O Santiago Bernabéu, hoje, ficou só de lembrança – o Barcelona saiu de campo com a sensação de quem acabou de ganhar um presente de Natal antes da hora!

## Narração: tecnico

**Primeiro tempo – o início da avalanche catalã**  
O duelo entre Real Madrid e Barcelona começou com a posse claramente a favor dos visitantes: 58 % de domínio e 671 passes completados com 88,1 % de precisão. Essa superioridade no toque permitiu que o Barcelona criasse a primeira grande oportunidade já aos 11 minutos. Luis Suárez, à esquerda, recebeu um cruzamento preciso de Sergi Roberto e, com a frieza de um artilheiro, finalizou de pé, abrindo o placar. O Real, que ainda mantinha 42 % de posse e 486 passes a 78,8 % de acerto, tentou reagir, mas o primeiro cartão amarelo saiu aos 23 minutos para James Rodríguez, já sinalizando a falta de disciplina defensiva. Ainda no primeiro tempo, aos 39 minutos, Neymar recebeu um passe milimétrico de Andrés Iniesta e, com um drible curto, bateu firme no canto esquerdo, ampliando para 2 × 0. O Barcelona já mostrava um xG de 1,34 contra 0,78 do Real, refletindo a qualidade das finalizações criadas.

**Segundo tempo – a consolidação do domínio**  
Com a vantagem de dois gols, o Barcelona manteve a pressão. O Real, já com 13 finalizações (7 a gol) mas sem conseguir balançar as redes, viu seu número de faltas subir para 17, enquanto o Barcelona cometia apenas 12. Aos 50 minutos, Sergio Ramos recebeu o segundo amarelo, reduzindo ainda mais a capacidade de reação do Madrid. Logo depois, aos 53 minutos, o Barcelona voltou a marcar: Andrés Iniesta, que havia dado a assistência ao Neymar, recebeu de volta de Neymar e, com um chute colocado, fez 3 × 0. A substituição de Javier Mascherano por Jérémy Mathieu aos 28 minutos e, mais tarde, a entrada de Lionel Messi no lugar de Ivan Rakitić (57’) mostraram a intenção do técnico catalão de manter o ritmo ofensivo, embora Messi ainda não tenha aparecido nas estatísticas de gols.

**Momento crítico – o vermelho e o quarto gol**  
A partida ganhou ainda mais dramatismo aos 84 minutos, quando Isco recebeu o cartão vermelho após a expulsão de um jogador do Real Madrid. O time merengue ficou com 10 homens, o que acabou refletindo na queda de sua precisão de passe (já em 78,8 %) e na perda de controle sobre o meio‑campo. Aproveitando a vantagem numérica, Luis Suárez, novamente na área, recebeu um cruzamento de Jordi Alba e, com a mesma eficiência de sua primeira cobrança, marcou o quarto e último gol aos 74 minutos, selando o 0 × 4 definitivo. O Barcelona terminou a partida com 18 finalizações (6 a gol) e um xG de 2,48, muito acima dos 1,34 do Real, evidenciando a superioridade criativa e a eficácia frente ao gol.

**Encerramento e estatísticas finais**  
O árbitro ainda mostrou a placa amarela a Daniel Carvajal (83’) e, ao final, Sergio Busquets recebeu o último cartão amarelo aos 92 minutos, mas já era tarde demais para mudar o rumo da partida. O Barcelona dominou em quase todos os quesitos: maior posse, mais passes, maior precisão, mais cantos (10 × 3 a favor do Real) e, sobretudo, a conversão de oportunidades em gols. O placar saiu 0 × 4 para o Barcelona, um resultado que reflete não só a qualidade individual de Suárez, Neymar, Iniesta e Neymar, mas também a disciplina tática e o controle de jogo que o time catalão impôs ao Real Madrid ao longo dos 90 minutos.
