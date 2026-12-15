# CRISP-DM

## 1. Entendimento do negócio
Objetivo: transformar eventos de uma partida em texto (resumo e narração) e estatísticas (perfis e comparações).

| Critério de sucesso | Verificação |
|---|---|
| Entradas e saídas validadas | testes de 422 e `response_model` |
| Agente responde perguntas por período usando ferramentas | teste de escolha de ferramenta |
| Sem estatísticas inventadas | ferramentas calculadas em pandas; teste de jogador inexistente |
| API e Streamlit independentes | ambos importam só `app/core` |

## 2. Entendimento dos dados
`sb.events(match_id)` retorna uma linha por evento. `data.diagnostico(df)` mostra tipos e nulos.

- `pass_outcome` nulo significa passe completo.
- Não há coluna única `card`: o cartão está em `foul_committed_card` ou `bad_behaviour_card`.
- Colunas opcionais podem não existir em uma partida.
- `period` 5 é a disputa de pênaltis e fica fora das estatísticas.
- Gol contra aparece como `Own Goal For` (time beneficiado).
- `minute` recomeça em 45 no 2º tempo, sobrepondo os acréscimos do 1º.

## 3. Preparação
Regras em `app/core/data.py`. Desarme = `Duel` do tipo `Tackle` (tentativas, com ou sem sucesso).
Minutos = tempo entre entrada e saída (substituição ou expulsão), incluindo acréscimos; por isso podem passar de 90.
Saídas temporárias para atendimento não são descontadas.

## 4. Modelagem
Prompts em `llm.py` recebem apenas fatos extraídos (JSON). O agente tem três ferramentas:
`consultar_eventos`, `ranking_jogadores` e `comparar_jogadores`.

## 5. Avaliação
`pytest`. Testes com LLM são pulados sem `LLM_MODEL`. Eles checam pouco: revise à mão algumas narrações
em cada estilo, comparando gols, minutos e cartões com a aba Eventos.

## 6. Implantação
Execução local com uvicorn e Streamlit (ver README).
