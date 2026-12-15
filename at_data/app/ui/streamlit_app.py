"""Interface. Executar: streamlit run app/ui/streamlit_app.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd
import plotly.express as px
import streamlit as st

from app.core import data, llm

st.set_page_config(page_title="Análise de Partidas", page_icon="⚽", layout="wide")

match_id = int(st.sidebar.number_input("ID da partida (StatsBomb)", min_value=1, value=3869685, step=1))
try:
    with st.spinner("Carregando eventos..."):
        df = data.carregar_eventos(match_id)
except data.MatchNotFound as exc:
    st.error(f"{exc} Confira o ID e a conexão.")
    st.stop()

# estado por partida, para não misturar textos e conversa
if st.session_state.get("match_id") != match_id:
    st.session_state.update(match_id=match_id, chat=[], textos={})

st.title("  x  ".join(f"{t} {g}" for t, g in data.placar(df).items()))
if pen := data.disputa_penaltis(df):
    st.caption("Pênaltis: " + ", ".join(f"{t} {g}" for t, g in pen.items()))

aba_ev, aba_jog, aba_txt, aba_chat = st.tabs(["Eventos", "Jogadores", "Resumo e narração", "Perguntar"])

with aba_ev:
    c1, c2 = st.columns([3, 1])
    opcoes = ["gol", "assistencia", "cartao_amarelo", "cartao_vermelho", "substituicao"]
    tipos = c1.multiselect("Tipos de evento", opcoes, default=["gol"])
    per = c2.selectbox("Período", [0, 1, 2, 3, 4], format_func=lambda p: "Todos" if p == 0 else str(p))
    eventos = data.eventos_principais(df, tipos, per or None) if tipos else []
    if eventos:
        st.dataframe(pd.DataFrame(eventos), hide_index=True, width="stretch")
    else:
        st.info("Nenhum evento com esses filtros.")

with aba_jog:
    tab = data.estatisticas(df)
    nomes = list(tab.index)
    c1, c2 = st.columns(2)
    a = c1.selectbox("Jogador", nomes)
    b = c2.selectbox("Comparar com", nomes, index=min(1, len(nomes) - 1))
    for col, nome in ((c1, a), (c2, b)):
        p = data.perfil_jogador(df, nome)
        col.caption(p["time"])
        m = col.columns(4)
        for box, (rotulo, chave) in zip(m, [("Minutos", "minutos"), ("Passes", "passes"),
                                            ("Finalizações", "finalizacoes"), ("Desarmes", "desarmes")]):
            box.metric(rotulo, p[chave])
    metricas = ["passes", "passes_certos", "finalizacoes", "gols", "assistencias", "desarmes", "interceptacoes"]
    escolhidas = list(dict.fromkeys([a, b]))
    longo = tab.loc[escolhidas, metricas].reset_index().melt("jogador", var_name="métrica", value_name="total")
    st.plotly_chart(px.bar(longo, x="métrica", y="total", color="jogador", barmode="group"), width="stretch")
    st.dataframe(tab, width="stretch")

with aba_txt:
    estilo = st.selectbox("Estilo da narração", list(llm.Estilo), format_func=lambda e: e.value)
    c1, c2 = st.columns(2)
    try:
        if c1.button("Gerar resumo"):
            with st.spinner("Escrevendo..."):
                st.session_state.textos["Resumo"] = llm.resumir(df)
        if c2.button("Gerar narração"):
            with st.spinner("Narrando..."):
                st.session_state.textos[f"Narração ({estilo.value})"] = llm.narrar(df, estilo)
    except llm.LLMError as exc:
        st.error(str(exc))
    for titulo, texto in st.session_state.textos.items():
        st.subheader(titulo)
        st.write(texto)

def mostrar(msg):
    with st.chat_message(msg["role"]):
        st.write(msg["content"])
        if msg["role"] == "assistant":
            usadas = msg.get("ferramentas")
            if usadas:
                with st.expander(f"Ferramentas usadas ({len(usadas)})"):
                    for u in usadas:
                        st.code(f"{u['ferramenta']}({u['argumentos']})", language="python")
            else:
                st.caption("Nenhuma ferramenta consultada: confira esta resposta.")


with aba_chat:
    for msg in st.session_state.chat:
        mostrar(msg)
    if pergunta := st.chat_input("Quem deu mais passes na partida?"):
        nova = {"role": "user", "content": pergunta}
        mostrar(nova)
        historico = st.session_state.chat + [nova]
        try:
            from app.core.agent import criar_agente, perguntar

            with st.spinner("Consultando os dados..."):
                texto, usadas = perguntar(criar_agente(df), historico)
            resposta = {"role": "assistant", "content": texto, "ferramentas": usadas}
            st.session_state.chat = historico + [resposta]
            mostrar(resposta)
        except llm.LLMError as exc:
            st.error(str(exc))
        except ImportError:
            st.error("Dependências do agente não instaladas. Rode pip install -r requirements.txt.")
