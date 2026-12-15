"""Ingestão (Fase 2) e preparação (Fase 3) dos eventos StatsBomb."""
import unicodedata
from functools import lru_cache

import pandas as pd

COLUNAS = [
    "type", "player", "team", "minute", "second", "period", "index", "pass_outcome",
    "shot_outcome", "shot_type", "pass_goal_assist", "duel_type", "foul_committed_card",
    "bad_behaviour_card", "substitution_replacement", "tactics",
]
INICIO_PERIODO = {1: 0, 2: 45, 3: 90, 4: 105}  # 5 = disputa de pênaltis


class MatchNotFound(Exception):
    pass


class PlayerNotFound(Exception):
    pass


def preparar(bruto: pd.DataFrame) -> pd.DataFrame:
    """Garante colunas opcionais (ausentes quando o evento não ocorre) e ordena."""
    df = bruto.copy()
    for col in COLUNAS:
        if col not in df.columns:
            df[col] = None
    return df.sort_values(["period", "index"]).reset_index(drop=True)


@lru_cache(maxsize=16)
def carregar_eventos(match_id: int) -> pd.DataFrame:
    """Dados brutos da partida (preparados). Não altere o DataFrame retornado."""
    from statsbombpy import sb

    try:
        bruto = sb.events(match_id=match_id)
    except Exception as exc:
        # a biblioteca falha de formas diferentes para ID inexistente
        raise MatchNotFound(f"Não foi possível carregar a partida {match_id}: {exc}") from exc
    if bruto is None or len(bruto) == 0:
        raise MatchNotFound(f"Partida {match_id} sem eventos.")
    return preparar(bruto)


def diagnostico(df: pd.DataFrame) -> pd.DataFrame:
    """Esquema e nulos. Nulo em pass_outcome significa passe completo."""
    cols = [c for c in COLUNAS if c in df.columns]
    return pd.DataFrame({"tipo": df[cols].dtypes.astype(str), "pct_nulos": df[cols].isna().mean().round(3)})


def em_jogo(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["period"] <= 4]


def times(df):
    return [t for t in df["team"].dropna().unique()]


def placar(df) -> dict:
    d = em_jogo(df)
    gols = d[((d["type"] == "Shot") & (d["shot_outcome"] == "Goal")) | (d["type"] == "Own Goal For")]
    return {t: int((gols["team"] == t).sum()) for t in times(df)}


def disputa_penaltis(df) -> dict:
    d = df[df["period"] == 5]
    if d.empty:
        return {}
    return {t: int(((d["team"] == t) & (d["shot_outcome"] == "Goal")).sum()) for t in times(df)}


def eventos_principais(df, tipos=None, periodo=None) -> list[dict]:
    """Gols, assistências, cartões e substituições em ordem cronológica."""
    d = em_jogo(df)
    if periodo:
        d = d[d["period"] == periodo]
    saida = []
    for r in d.to_dict("records"):
        base = {"minuto": int(r["minute"]), "periodo": int(r["period"]), "time": r["team"],
                "jogador": r["player"] if isinstance(r["player"], str) else None}
        tipo = r["type"]
        if tipo == "Shot" and r["shot_outcome"] == "Goal":
            saida.append({**base, "evento": "gol", "penalti": r["shot_type"] == "Penalty"})
        elif tipo == "Own Goal For":
            saida.append({**base, "evento": "gol", "contra": True})
        elif tipo == "Pass" and r["pass_goal_assist"] is True:
            saida.append({**base, "evento": "assistencia"})
        elif tipo == "Substitution":
            saida.append({**base, "evento": "substituicao", "entrou": r["substitution_replacement"]})
        cartao = next((c for c in (r["foul_committed_card"], r["bad_behaviour_card"]) if isinstance(c, str)), None)
        if cartao:
            nome = "cartao_amarelo" if cartao == "Yellow Card" else "cartao_vermelho"
            saida.append({**base, "evento": nome})
    return [e for e in saida if not tipos or e["evento"] in tipos]


def minutos_jogados(df) -> dict[str, int]:
    """Minutos em campo, com acréscimos e prorrogação."""
    d = em_jogo(df)
    deslocamento, acumulado, tempos = {}, 0, []
    for p, g in d.groupby("period"):
        inicio = INICIO_PERIODO[int(p)] * 60
        segundos = g["minute"] * 60 + g["second"].fillna(0) - inicio
        deslocamento[p] = acumulado - inicio
        acumulado += segundos.max()
    entrou, saiu = {}, {}
    for r in d.to_dict("records"):
        t = r["minute"] * 60 + (r["second"] if pd.notna(r["second"]) else 0) + deslocamento[r["period"]]
        if r["type"] == "Starting XI" and isinstance(r["tactics"], dict):
            for j in r["tactics"].get("lineup", []):
                entrou[j["player"]["name"]] = 0
        elif r["type"] == "Substitution":
            saiu[r["player"]] = t
            entrou[r["substitution_replacement"]] = t
        cartoes = (r["foul_committed_card"], r["bad_behaviour_card"])
        if any(c in ("Red Card", "Second Yellow") for c in cartoes):
            saiu[r["player"]] = t
    return {j: max(0, round((saiu.get(j, acumulado) - t) / 60)) for j, t in entrou.items()}


def _norm(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().casefold()


def jogadores(df) -> list[str]:
    nomes = set(df["player"].dropna()) | set(minutos_jogados(df))
    return sorted(n for n in nomes if isinstance(n, str))


def resolver_jogador(df, nome: str) -> str:
    """Aceita nome parcial e sem acentos; recusa nomes ambíguos."""
    alvo = _norm(nome).split()
    todos = jogadores(df)
    exatos = [j for j in todos if _norm(j) == _norm(nome)]
    achados = exatos or [j for j in todos if alvo and all(p in _norm(j) for p in alvo)]
    if len(achados) != 1:
        detalhe = f"ambíguo entre {achados}" if achados else "não encontrado"
        raise PlayerNotFound(f"Jogador '{nome}' {detalhe}.")
    return achados[0]


def estatisticas(df, periodo=None) -> pd.DataFrame:
    """Uma linha por jogador. Minutos são sempre os da partida inteira."""
    d = em_jogo(df)
    if periodo:
        d = d[d["period"] == periodo]
    d = d[d["player"].notna()]
    cartoes = d["foul_committed_card"].fillna(d["bad_behaviour_card"])
    marcas = pd.DataFrame({
        "jogador": d["player"],
        "passes": d["type"] == "Pass",
        "passes_certos": (d["type"] == "Pass") & d["pass_outcome"].isna(),
        "finalizacoes": d["type"] == "Shot",
        "gols": (d["type"] == "Shot") & (d["shot_outcome"] == "Goal"),
        "assistencias": d["pass_goal_assist"] == True,  # noqa: E712
        "desarmes": (d["type"] == "Duel") & (d["duel_type"] == "Tackle"),
        "interceptacoes": d["type"] == "Interception",
        "faltas": d["type"] == "Foul Committed",
        "amarelos": cartoes.isin(["Yellow Card", "Second Yellow"]),
        "vermelhos": cartoes.isin(["Red Card", "Second Yellow"]),
    })
    tab = marcas.groupby("jogador").sum().astype(int)
    minutos = minutos_jogados(df)
    tab = tab.reindex(sorted(set(tab.index) | set(minutos)), fill_value=0)
    tab["minutos"] = [minutos.get(j, 0) for j in tab.index]
    tab["precisao_passe"] = (100 * tab["passes_certos"] / tab["passes"].where(tab["passes"] > 0)).fillna(0).round(1)
    equipe = df.dropna(subset=["player"]).groupby("player")["team"].first()
    tab.insert(0, "time", [equipe.get(j, "") for j in tab.index])
    tab.index.name = "jogador"
    return tab


def perfil_jogador(df, nome: str, periodo=None) -> dict:
    jogador = resolver_jogador(df, nome)
    tab = estatisticas(df, periodo)
    return {"jogador": jogador, **tab.loc[[jogador]].to_dict("records")[0]}


def comparar(df, a: str, b: str, periodo=None) -> list[dict]:
    return [perfil_jogador(df, a, periodo), perfil_jogador(df, b, periodo)]


def fatos_partida(df) -> dict:
    return {"placar": placar(df), "penaltis": disputa_penaltis(df), "eventos": eventos_principais(df)}
