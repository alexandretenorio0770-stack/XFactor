"""Agente ReAct com ferramentas presas a uma partida."""
import json

from langchain.agents import create_agent
from langchain.tools import tool

from . import data
from .llm import LLMError, explicar, modelo

METRICAS = ["passes", "passes_certos", "finalizacoes", "gols", "assistencias", "desarmes",
            "interceptacoes", "faltas", "amarelos", "vermelhos", "minutos"]

SISTEMA = (
    "Você analisa uma única partida de futebol. Responda em português, apenas com dados "
    "retornados pelas ferramentas; nunca use conhecimento prévio sobre o jogo. "
    "periodo: 0 = partida toda, 1 = primeiro tempo, 2 = segundo tempo, 3 e 4 = prorrogação. "
    "Informe empates. Se o dado não existir, diga que não está disponível."
)


def _json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False)


def criar_ferramentas(df):
    @tool
    def consultar_eventos(tipo: str = "", periodo: int = 0) -> str:
        """Lista gols, assistências, cartões e substituições, e o placar final.
        tipo: gol, assistencia, cartao_amarelo, cartao_vermelho, substituicao ou vazio (todos)."""
        eventos = data.eventos_principais(df, [tipo] if tipo else None, periodo or None)
        return _json({"placar_final": data.placar(df), "penaltis": data.disputa_penaltis(df), "eventos": eventos})

    @tool
    def ranking_jogadores(metrica: str, periodo: int = 0, top: int = 5) -> str:
        """Ranking por métrica: passes, passes_certos, finalizacoes, gols, assistencias, desarmes,
        interceptacoes, faltas, amarelos, vermelhos ou minutos. Ex.: quem deu mais passes."""
        if metrica not in METRICAS:
            return f"Métrica inválida. Use uma de: {METRICAS}"
        tab = data.estatisticas(df, periodo or None).nlargest(max(1, min(top, 15)), metrica, keep="all")
        return _json(tab.reset_index()[["jogador", "time", metrica]].to_dict("records"))

    @tool
    def comparar_jogadores(jogador_a: str, jogador_b: str, periodo: int = 0) -> str:
        """Compara as estatísticas de dois jogadores (nomes parciais são aceitos)."""
        try:
            return _json(data.comparar(df, jogador_a, jogador_b, periodo or None))
        except data.PlayerNotFound as exc:
            return str(exc)

    return [consultar_eventos, ranking_jogadores, comparar_jogadores]


def criar_agente(df):
    return create_agent(modelo(), criar_ferramentas(df), system_prompt=SISTEMA)


def perguntar(agente, historico: list[dict]) -> tuple[str, list[dict]]:
    """Retorna a resposta e as ferramentas chamadas neste turno."""
    mensagens = [{"role": m["role"], "content": m["content"]} for m in historico]
    try:
        saida = agente.invoke({"messages": mensagens}, {"recursion_limit": 12})
    except Exception as exc:
        if type(exc).__name__ == "GraphRecursionError":
            raise LLMError("O agente excedeu o limite de passos. Reformule a pergunta.") from exc
        raise LLMError(explicar(exc)) from exc
    novas = saida["messages"][len(mensagens):]
    ferramentas = [{"ferramenta": c["name"], "argumentos": c["args"]}
                   for m in novas for c in getattr(m, "tool_calls", [])]
    texto = saida["messages"][-1].text
    if not texto or not texto.strip():
        raise LLMError("O agente devolveu uma resposta vazia. Tente novamente.")
    return texto.strip(), ferramentas
