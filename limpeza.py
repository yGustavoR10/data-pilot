"""Camada 1: limpa o sales.csv e salva o sales_limpo.csv."""
import unicodedata
from pathlib import Path

import pandas as pd

PASTA = Path(__file__).parent / "dados"
ARQUIVO_BRUTO = PASTA / "sales.csv"
ARQUIVO_LIMPO = PASTA / "sales_limpo.csv"

# Nome usado no projeto -> outros nomes aceitos na planilha
COLUNAS = {
    "pedido_id": ["order_id", "id_pedido", "pedido"],
    "data": ["order_date", "date", "data_pedido"],
    "cliente_id": ["customer_id", "id_cliente", "cliente", "customer"],
    "cidade": ["city", "customer_city"],
    "categoria": ["category", "product_category"],
    "produto": ["product", "product_name"],
    "quantidade": ["quantity", "qty"],
    "preco_unitario": ["unit_price", "price", "preco"],
    "status": ["order_status", "situacao"],
}
STATUS = {
    "concluido": "Concluído", "completed": "Concluído", "complete": "Concluído", "entregue": "Concluído",
    "cancelado": "Cancelado", "cancelled": "Cancelado", "canceled": "Cancelado",
    "pendente": "Pendente", "pending": "Pendente",
}


def sem_acento(texto):
    """Deixa o texto minúsculo, sem acento e sem espaços nas pontas."""
    texto = unicodedata.normalize("NFKD", str(texto))
    return "".join(letra for letra in texto if not unicodedata.combining(letra)).strip().lower()


def padronizar_colunas(df):
    apelidos = {apelido: nome for nome, lista in COLUNAS.items() for apelido in [nome, *lista]}
    df = df.rename(columns=lambda coluna: apelidos.get(sem_acento(coluna), coluna))
    faltando = [nome for nome in COLUNAS if nome not in df.columns]
    if faltando:
        raise ValueError(f"Colunas não encontradas no sales.csv: {', '.join(faltando)}")
    return df[list(COLUNAS)].copy()


def converter_datas(coluna):
    """Aceita 2025-03-15 e 15/03/2025 na mesma coluna."""
    texto = coluna.astype(str).str.strip()
    iso = pd.to_datetime(texto.str[:10], format="%Y-%m-%d", errors="coerce")
    brasileira = pd.to_datetime(texto.str[:10], format="%d/%m/%Y", errors="coerce")
    return iso.fillna(brasileira)


def limpar(df):
    df = padronizar_colunas(df)
    df["data"] = converter_datas(df["data"])
    df["status"] = df["status"].map(lambda valor: STATUS.get(sem_acento(valor), "Outro"))
    for coluna in ("quantidade", "preco_unitario"):
        df[coluna] = pd.to_numeric(df[coluna], errors="coerce")
    df["cidade"] = df["cidade"].fillna("Não informada")

    # As duplicadas saem depois da padronização: "concluido" e "Concluído" são a mesma linha
    df = df.drop_duplicates()
    # Sem data, quantidade ou preço não dá para calcular a receita
    df = df.dropna(subset=["data", "quantidade", "preco_unitario"])

    df["receita"] = (df["quantidade"] * df["preco_unitario"]).round(2)
    return df.sort_values(["data", "pedido_id"]).reset_index(drop=True)


def preparar():
    bruto = pd.read_csv(ARQUIVO_BRUTO)
    limpo = limpar(bruto)
    limpo.to_csv(ARQUIVO_LIMPO, sep=";", decimal=",", index=False, encoding="utf-8-sig")
    print(f"Linhas na planilha: {len(bruto)} | Linhas após a limpeza: {len(limpo)}")
    return limpo


def carregar():
    """Lê o arquivo limpo com o mesmo separador e decimal usados ao salvar."""
    if not ARQUIVO_LIMPO.exists():
        preparar()
    return pd.read_csv(ARQUIVO_LIMPO, sep=";", decimal=",", parse_dates=["data"], encoding="utf-8-sig")


if __name__ == "__main__":
    preparar()
