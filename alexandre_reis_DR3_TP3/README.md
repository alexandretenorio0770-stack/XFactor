#  FinAdvisor AI — Agente Inteligente com LangChain e ReAct

## 1. Descrição do Problema e da Solução
**Problema:** Investidores iniciantes e analistas frequentemente precisam cruzar dados dinâmicos (como taxas de câmbio em tempo real) com projeções matemáticas (juros compostos). Fazer isso manualmente exige consultar sites de cotação, converter valores e recalcular cenários em planilhas a cada nova variação de prazo ou taxa.

**Solução:** O **FinAdvisor AI** é um agente conversacional desenvolvido com **LangChain** e arquitetura **ReAct (Reasoning and Acting)**. Ele interpreta solicitações em linguagem natural, decide autonomamente quais ferramentas externas acionar, executa cálculos em múltiplas etapas e mantém o contexto da conversa através de memória conversacional.

* **Público-alvo:** Investidores pessoa física, estudantes e analistas financeiros.
* **Ferramentas implementadas (`tools.py`):**
  1. `consultar_cotacao_moeda`: Integra-se via REST à *AwesomeAPI* para buscar cotações atualizadas (USD, EUR, BTC).
  2. `calcular_juros_compostos`: Executa simulações matemáticas de rendimento composto.

---

## 2. Instruções para Execução

### Pré-requisitos
* Python 3.10+
* Chave de API da OpenAI (`OPENAI_API_KEY`)

### Passo a Passo
1. Clone o repositório:
   ```bash
   git clone [https://github.com/seu-usuario/alexandre_reis_DR3_TP3.git](https://github.com/seu-usuario/alexandre_reis_DR3_TP3.git)
   cd alexandre_reis_DR3_TP3

3. Casos de Uso Testados e Resultados Observados
- Caso de Uso 1: Consulta Simples de Cotação
Entrada: "Qual a cotação atual do dólar?"

    Raciocínio ReAct: O agente identificou a necessidade de dados externos, acionou consultar_cotacao_moeda("USD-BRL") e retornou o valor atualizado da API.

- Caso de Uso 2: Raciocínio Encadeado Multi-etapas
Entrada: "Se eu investir 1000 dólares hoje a uma taxa de 1% ao mês durante 12 meses, qual será o montante final em reais?"

    Raciocínio ReAct:

    Chamou calcular_juros_compostos("1000,1,12") obtendo o montante de US$ 1.126,83.

    Chamou consultar_cotacao_moeda("USD-BRL").

    Multiplicou o montante em dólar pela cotação obtida e apresentou o resultado final consolidado em Reais.

- Caso de Uso 3: Memória Conversacional (Contexto)
Entrada: "E se eu mudar o prazo desse mesmo investimento para 24 meses?"

    Resultado: Sem que o usuário precisasse repetir o valor inicial (1.000 dólares) ou a taxa (1% ao mês), o agente recuperou os parâmetros do histórico (ChatMessageHistory), recalculou para 24 meses e atualizou o valor final em reais.

4. Reflexão: Agente Inteligente vs. Abordagem Manual
Sem o uso de um agente baseado em ReAct e LLMs, o usuário precisaria abrir manualmente um portal financeiro para consultar o câmbio, abrir uma calculadora financeira ou planilha para aplicar a fórmula 
𝑀
=
𝐶
⋅
(
1
+
𝑖
)
𝑡
M=C⋅(1+i) 
t
 , realizar a conversão cambial manualmente e refazer todo o processo do zero a cada alteração de cenário.

    O agente automatiza a orquestração entre busca de dados em tempo real e processamento matemático, eliminando erros manuais de digitação e permitindo simulações iterativas em linguagem natural.

5. Declaração de Uso de Inteligência Artificial
    Em conformidade com as diretrizes acadêmicas da disciplina, declara-se que ferramentas de Inteligência Artificial Generativa (Google Gemini) foram utilizadas como apoio na estruturação modular do código, formatação do template de prompt ReAct para o LangChain e revisão da documentação deste repositório. Todos os códigos e testes foram validados e executados pelo autor.