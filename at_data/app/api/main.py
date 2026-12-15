"""API REST. Executar: uvicorn app.api.main:app --reload"""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.core import data, llm

app = FastAPI(title="Análise de Partidas", version="1.0.0")


class Partida(BaseModel):
    model_config = ConfigDict(extra="forbid")
    match_id: int = Field(gt=0, examples=[3869685])


class PedidoPerfil(Partida):
    player_name: str = Field(min_length=2, max_length=100, examples=["Messi"])
    period: int | None = Field(default=None, ge=1, le=4)


class PedidoNarracao(Partida):
    style: llm.Estilo = llm.Estilo.formal


class Resumo(BaseModel):
    match_id: int
    score: dict[str, int]
    penalty_shootout: dict[str, int]
    summary: str


class Narracao(BaseModel):
    match_id: int
    style: llm.Estilo
    narration: str


class Perfil(BaseModel):
    jogador: str
    time: str
    minutos: int
    passes: int
    passes_certos: int
    precisao_passe: float
    finalizacoes: int
    gols: int
    assistencias: int
    desarmes: int
    interceptacoes: int
    faltas: int
    amarelos: int
    vermelhos: int


def _erro(status: int):
    def handler(_: Request, exc: Exception):
        return JSONResponse(status_code=status, content={"detail": str(exc)})

    return handler


app.add_exception_handler(data.MatchNotFound, _erro(404))
app.add_exception_handler(data.PlayerNotFound, _erro(404))
app.add_exception_handler(llm.LLMError, _erro(502))


@app.post("/match_summary", response_model=Resumo)
def match_summary(p: Partida):
    df = data.carregar_eventos(p.match_id)
    return Resumo(match_id=p.match_id, score=data.placar(df),
                  penalty_shootout=data.disputa_penaltis(df), summary=llm.resumir(df))


@app.post("/player_profile", response_model=Perfil)
def player_profile(p: PedidoPerfil):
    return data.perfil_jogador(data.carregar_eventos(p.match_id), p.player_name, p.period)


@app.post("/match_narration", response_model=Narracao)
def match_narration(p: PedidoNarracao):
    df = data.carregar_eventos(p.match_id)
    return Narracao(match_id=p.match_id, style=p.style, narration=llm.narrar(df, p.style))
