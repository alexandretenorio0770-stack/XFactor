import streamlit as st
from agent import obter_agente_conversacional

# Configuração da página
st.set_page_config(page_title="FinAdvisor AI - Agente ReAct", page_icon="💹", layout="centered")

st.title(" FinAdvisor AI")
st.caption("Assistente Financeiro Inteligente com Arquitetura ReAct, Ferramentas Externas e Memória.")

# Barra lateral com instruções e casos de uso
with st.sidebar:
    st.header("Sobre o Projeto")
    st.markdown("""
    Este agente utiliza o framework **ReAct** para raciocinar e acionar ferramentas em tempo real:
    -  **Cotação de Moedas:** Consulta API externa (USD, EUR, BTC).
    -  **Calculadora de Juros:** Simula investimentos compostos.
    -  **Memória:** Lembra o contexto das perguntas anteriores.
    """)
    
    st.divider()
    st.subheader("Exemplos de Teste (Casos de Uso)")
    st.info("1. Qual a cotação atual do dólar e do euro?")
    st.info("2. Se eu investir 1000 dólares hoje a 1% ao mês por 12 meses, quanto terei em reais no final?")
    st.info("3. E se eu mudar o prazo desse mesmo investimento para 24 meses?")
    
    if st.button("🗑️ Limpar Histórico da Conversa"):
        st.session_state.messages = []
        st.session_state.session_id = str(hash(st.session_state.get("session_id", "default") + "new"))
        st.rerun()

# Inicializa o agente e o histórico na sessão do Streamlit
if "agente" not in st.session_state:
    st.session_state.agente = obter_agente_conversacional()

if "session_id" not in st.session_state:
    st.session_state.session_id = "sessao_usuario_padrao"

if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Olá! Sou o FinAdvisor AI. Posso consultar cotações de moedas em tempo real e simular investimentos com juros compostos. Como posso ajudar?"}
    ]

# Renderiza mensagens anteriores
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Campo de entrada do usuário
if prompt := st.chat_input("Digite sua dúvida financeira..."):
    # Exibe e salva pergunta do usuário
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Executa o agente ReAct com memória
    with st.chat_message("assistant"):
        with st.spinner("Raciocinando e consultando ferramentas..."):
            try:
                config = {"configurable": {"thread_id": st.session_state.session_id}}
                resposta = st.session_state.agente.invoke(
                    {"messages": [("user", prompt)]},
                    config=config
                )
                # Pega o conteúdo da última mensagem gerada pelo agente
                texto_final = resposta["messages"][-1].content
                st.markdown(texto_final)
                st.session_state.messages.append({"role": "assistant", "content": texto_final})
            except Exception as e:
                erro_msg = f"Ocorreu um erro ao processar sua solicitação: {str(e)}"
                st.error(erro_msg)