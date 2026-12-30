"""Camada 2: uma função para cada pergunta de negócio.

O painel e o chat usam estas mesmas funções, por isso os números sempre batem.
"""
import pandas as pd


def filtrar(df, categoria=None, data_inicio=None, data_fim=None):
    if categoria:
        df = df[df["categoria"] == categoria]
    if data_inicio is not None:
        df = df[df["data"] >= pd.Timestamp(data_inicio)]
    if data_fim is not None:
        df = df[df["data"] < pd.Timestamp(data_fim) + pd.Timedelta(days=1)]
    return df


def concluidos(df):
    return df[df["status"] == "Concluído"]


def receita_total(df):
    return round(float(concluidos(df)["receita"].sum()), 2)


def total_pedidos(df):
    return int(concluidos(df)["pedido_id"].nunique())


def ticket_medio(df):
    pedidos = total_pedidos(df)
    return round(receita_total(df) / pedidos, 2) if pedidos else 0.0


def clientes_unicos(df):
    return int(concluidos(df)["cliente_id"].nunique())


def receita_media_por_cliente(df):
    clientes = clientes_unicos(df)
    return round(receita_total(df) / clientes, 2) if clientes else 0.0


def taxa_cancelamento(df):
    """Percentual de cancelados. É a única métrica que olha todos os pedidos."""
    total = df["pedido_id"].nunique()
    cancelados = df.loc[df["status"] == "Cancelado", "pedido_id"].nunique()
    return round(100 * cancelados / total, 2) if total else 0.0


def receita_por_mes(df):
    vendas = concluidos(df)
    por_mes = vendas.groupby(vendas["data"].dt.strftime("%Y-%m"))["receita"].sum().round(2)
    return por_mes.rename_axis("mes").reset_index()


def cidades_que_mais_vendem(df, quantidade=5):
    por_cidade = concluidos(df).groupby("cidade")["receita"].sum().round(2)
    return por_cidade.sort_values(ascending=False).head(quantidade).reset_index()


def em_reais(valor):
    return "R$ " + f"{valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def em_percentual(valor):
    return f"{valor:.2f}%".replace(".", ",")
