import requests
from langchain_core.tools import tool


@tool
def consultar_cotacao_moeda(par_moedas: str) -> str:
    """
    Consulta a cotação atual de uma moeda em relação ao Real (BRL).
    O parâmetro 'par_moedas' deve estar no formato 'USD-BRL', 'EUR-BRL' ou 'BTC-BRL'.
    Retorna o valor atual de compra da moeda.
    """
    try:
        par = par_moedas.strip().upper()
        url = f"https://economia.awesomeapi.com.br/json/last/{par}"
        response = requests.get(url, timeout=5)
        response.raise_for_status()

        dados = response.json()
        chave = par.replace("-", "")

        if chave not in dados:
            return f"Erro: Par de moedas '{par}' não encontrado. Use formatos como USD-BRL ou EUR-BRL."

        valor_atual = float(dados[chave]["bid"])
        nome = dados[chave]["name"]
        return f"A cotação atual de {nome} ({par}) é R$ {valor_atual:.2f}."

    except requests.exceptions.RequestException as e:
        return f"Erro de conexão ao consultar a API de câmbio: {str(e)}"
    except Exception as e:
        return f"Erro inesperado ao processar cotação: {str(e)}"


@tool
def calcular_juros_compostos(dados_simulacao: str) -> str:
    """
    Calcula o montante final de um investimento com juros compostos.
    A entrada 'dados_simulacao' DEVE ser uma string separada por vírgulas no formato exato:
    'capital_inicial,taxa_mensal_percentual,meses'
    Exemplo: '1000,1.5,12' para R$ 1000 a 1.5% ao mês por 12 meses.
    """
    try:
        partes = [p.strip() for p in dados_simulacao.split(",")]
        if len(partes) != 3:
            return "Erro de formato. Envie exatamente 3 números separados por vírgula: 'capital,taxa,meses'."

        capital = float(partes[0])
        taxa = float(partes[1]) / 100.0
        meses = int(float(partes[2]))

        montante = capital * ((1 + taxa) ** meses)
        juros_totais = montante - capital

        return (
            f"Simulação concluída: Capital inicial de {capital:.2f}, "
            f"rendendo {partes[1]}% ao mês por {meses} meses resulta em um "
            f"Montante Final de {montante:.2f} (Lucro de {juros_totais:.2f})."
        )
    except ValueError:
        return "Erro: Certifique-se de que capital, taxa e meses sejam valores numéricos válidos."
    except Exception as e:
        return f"Erro no cálculo financeiro: {str(e)}"
