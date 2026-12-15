# Análise de Partidas de Futebol

Resumos, narrações, perfis de jogadores e um agente conversacional sobre os dados abertos da StatsBomb,
em duas interfaces independentes: API FastAPI e app Streamlit com LangChain.

## Arquitetura

```
StatsBomb → data.py (ingestão e preparação) → llm.py / agent.py → api/ ou ui/
```

```
app/core/   data.py, llm.py, agent.py
app/api/    main.py
app/ui/     streamlit_app.py
tests/      test_app.py
docs/       crisp_dm.md  (as 6 fases aplicadas)
```

## Instalação (Python 3.10+, exigido pelo LangChain 1.x)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # preencha LLM_MODEL e a chave do provedor
```

## Execução

```bash
uvicorn app.api.main:app --reload        # documentação em http://127.0.0.1:8000/docs
streamlit run app/ui/streamlit_app.py
pytest
```

Perfis e tabelas funcionam sem LLM. Resumo, narração e agente exigem a chave.
Partida de exemplo: `3869685` (Argentina x França, final da Copa de 2022).

Dados brutos: `from app.core.data import carregar_eventos, diagnostico`.

## Exemplos

### POST /match_summary
```json
{"match_id": 3869685}
```
```json
{"match_id": 3869685, "score": {"Time A": 2, "Time B": 1}, "penalty_shootout": {},
 "summary": "O Time A venceu o Time B por 2 a 1..."}
```

![1](images\1.png)

### POST /player_profile
```json
{"match_id": 3869685, "player_name": "Messi", "period": 1}
```
```json
{"jogador": "Nome completo", "time": "Time A", "minutos": 90, "passes": 40, "passes_certos": 34,
 "precisao_passe": 85.0, "finalizacoes": 3, "gols": 1, "assistencias": 0, "desarmes": 1,
 "interceptacoes": 0, "faltas": 1, "amarelos": 0, "vermelhos": 0}
```

![2](images\2.png)

Com `period`, as estatísticas são do período; `minutos` continua sendo o da partida.

### POST /match_narration
```json
{"match_id": 3869685, "style": "humoristico"}
```
```json
{"match_id": 3869685, "style": "humoristico", "narration": "..."}
```

![2](images\3.png)

Erros: `422` entrada inválida, `404` partida ou jogador não encontrado (ou nome ambíguo), `502` falha no LLM.

### Perguntas para o agente
- Quem deu mais passes na partida?
- Qual jogador teve mais finalizações no primeiro tempo?
- Compare Messi e Mbappé.

## Guia de commits

```
chore: estrutura inicial e requirements
feat(data): ingestão e diagnóstico dos eventos
feat(data): agregações de eventos e jogadores
feat(llm): resumo e narração por estilo
feat(agent): agente ReAct com ferramentas
feat(api): endpoints com schemas Pydantic
feat(ui): app Streamlit
test: preparação, API e agente
docs: README e CRISP-DM
```

Publicação: crie um repositório vazio no GitHub, rode `git init`, faça um commit por etapa e `git push`.
Confirme que `.env` não foi versionado.

## Dados
[StatsBomb Open Data](https://github.com/statsbomb/open-data). Siga os termos de uso e cite a fonte.
