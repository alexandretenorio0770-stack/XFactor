"""Fase 5. Os testes com LLM real só rodam se LLM_MODEL estiver definido."""
import os

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from app.core import data, llm


def ev(tipo, time, jogador=None, minuto=0, periodo=1, **extra):
    return {"type": tipo, "team": time, "player": jogador, "minute": minuto, "second": 0, "period": periodo, **extra}


@pytest.fixture
def df():
    xi = lambda nome: {"lineup": [{"player": {"name": nome}}]}
    linhas = [
        ev("Starting XI", "A", tactics=xi("João Silva")),
        ev("Starting XI", "B", tactics=xi("Pedro Souza")),
        ev("Pass", "A", "João Silva", 10),
        ev("Pass", "A", "João Silva", 11, pass_outcome="Incomplete"),
        ev("Shot", "A", "João Silva", 20, shot_outcome="Goal"),
        ev("Substitution", "B", "Pedro Souza", 45, 2, substitution_replacement="Lucas Lima"),
        ev("Half End", "A", minuto=45),
        ev("Own Goal For", "B", minuto=80, periodo=2),
        ev("Pass", "A", "João Silva", 90, 2),
        ev("Half End", "A", minuto=90, periodo=2),
        ev("Shot", "A", "João Silva", 120, 5, shot_outcome="Goal"),
    ]
    return data.preparar(pd.DataFrame([{**l, "index": i} for i, l in enumerate(linhas)]))


def test_placar_ignora_disputa_de_penaltis(df):
    assert data.placar(df) == {"A": 1, "B": 1}
    assert data.disputa_penaltis(df) == {"A": 1, "B": 0}


def test_perfil(df):
    p = data.perfil_jogador(df, "joao")
    assert (p["passes"], p["passes_certos"], p["gols"], p["minutos"]) == (3, 2, 1, 90)
    assert data.perfil_jogador(df, "lucas")["minutos"] == 45
    assert data.perfil_jogador(df, "joao", periodo=1)["passes"] == 2


def test_jogador_inexistente(df):
    with pytest.raises(data.PlayerNotFound):
        data.perfil_jogador(df, "Neymar")


@pytest.mark.parametrize("rota,corpo", [
    ("/match_summary", {"match_id": -1}),
    ("/match_summary", {"match_id": "abc"}),
    ("/match_summary", {"match_id": 1, "extra": True}),
    ("/player_profile", {"match_id": 1}),
    ("/match_narration", {"match_id": 1, "style": "epico"}),
])
def test_api_rejeita_entrada_invalida(rota, corpo):
    assert TestClient(app).post(rota, json=corpo).status_code == 422


def test_api_perfil(df, monkeypatch):
    monkeypatch.setattr(data, "carregar_eventos", lambda _: df)
    r = TestClient(app).post("/player_profile", json={"match_id": 1, "player_name": "joao"})
    assert r.status_code == 200 and r.json()["gols"] == 1


def test_ferramentas_nao_inventam(df):
    pytest.importorskip("langchain")
    from app.core.agent import criar_ferramentas

    _, ranking, comparar = criar_ferramentas(df)
    assert "João Silva" in ranking.invoke({"metrica": "passes", "top": 1})
    assert "não encontrado" in comparar.invoke({"jogador_a": "joao", "jogador_b": "Neymar"})


precisa_llm = pytest.mark.skipif(not os.getenv("LLM_MODEL"), reason="sem LLM configurado")


@precisa_llm
def test_agente_escolhe_ferramenta(df):
    from app.core.agent import criar_agente

    saida = criar_agente(df).invoke({"messages": [("human", "Quem deu mais passes na partida?")]})
    chamadas = [c["name"] for m in saida["messages"] for c in getattr(m, "tool_calls", [])]
    assert "ranking_jogadores" in chamadas
    assert "João" in saida["messages"][-1].text


@precisa_llm
@pytest.mark.parametrize("estilo", list(llm.Estilo))
def test_narracao_preserva_artilheiro(df, estilo):
    # checagem mínima; a fidelidade completa pede revisão humana
    assert "João" in llm.narrar(df, estilo)


@pytest.mark.parametrize("resposta", ["", "   "])
def test_resposta_vazia_vira_erro(df, monkeypatch, resposta):
    falso = type("M", (), {"invoke": lambda self, _: type("R", (), {"text": resposta})()})
    monkeypatch.setattr(llm, "modelo", lambda: falso())
    with pytest.raises(llm.LLMError):
        llm.resumir(df)


def test_limite_de_uso_tem_mensagem_clara():
    erro = Exception()
    erro.status_code = 429
    assert "Limite" in llm.explicar(erro)
