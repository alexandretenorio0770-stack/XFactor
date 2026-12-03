import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

from tools import consultar_cotacao_moeda, calcular_juros_compostos

load_dotenv()


def obter_agente_conversacional():
    """Inicializa o LLM (Gemini), ferramentas, agente ReAct e memória conversacional."""

    # 1. Configura o LLM gratuito do Google Gemini
    llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0)

    # 2. Lista de ferramentas disponíveis
    tools = [consultar_cotacao_moeda, calcular_juros_compostos]

    # 3. Configura a memória conversacional
    memory = MemorySaver()

    # 4. Instrução do sistema
    system_prompt = (
        "Você é o FinAdvisor AI, um assistente financeiro inteligente, preciso e prestativo. "
        "Use suas ferramentas sempre que precisar consultar cotações de moedas em tempo real "
        "ou calcular juros compostos. Responda sempre em português de forma clara e bem formatada."
    )

    # 5. Cria o Agente ReAct com memória integrada
    agente = create_react_agent(
        model=llm,
        tools=tools,
        prompt=system_prompt,
        checkpointer=memory
    )

    return agente
