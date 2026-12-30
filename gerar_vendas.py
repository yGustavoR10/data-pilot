"""Gera o sales.csv: vendas fictícias de uma loja, com sujeira proposital para a limpeza."""
from pathlib import Path

import numpy as np
import pandas as pd

sorteio = np.random.default_rng(42)
PRODUTOS = {
    "Eletrônicos": [("Fone Bluetooth", 189.90), ("Smartwatch", 459.00), ("Caixa de Som", 279.90)],
    "Casa": [("Cafeteira", 249.90), ("Jogo de Panelas", 329.00), ("Luminária", 89.90)],
    "Moda": [("Tênis Casual", 219.90), ("Jaqueta", 189.00), ("Mochila", 149.90)],
    "Esportes": [("Bola de Futebol", 99.90), ("Kit Halteres", 179.90), ("Garrafa Térmica", 79.90)],
    "Livros": [("Python na Prática", 74.90), ("Romance Nacional", 44.90), ("Box de Ficção", 119.90)],
}
CIDADES = ["São Paulo", "Rio de Janeiro", "Belo Horizonte", "Curitiba", "Salvador", "Recife", "Porto Alegre", "Goiânia"]
PESOS = [0.27, 0.18, 0.15, 0.11, 0.09, 0.08, 0.07, 0.05]
STATUS = {  # o mesmo status escrito de vários jeitos
    "Concluído": ["Concluído", "concluido", "CONCLUÍDO", " Concluído "],
    "Cancelado": ["Cancelado", "cancelado", "CANCELADO "],
    "Pendente": ["Pendente", "pendente"],
}

cidade_do_cliente = {f"C{n:03d}": sorteio.choice(CIDADES, p=PESOS) for n in range(1, 181)}
dias = pd.date_range("2025-01-01", "2025-12-31")
peso_dia = np.where(dias.month >= 11, 1.8, 1.0)

linhas = []
for numero in range(1, 801):
    categoria = sorteio.choice(list(PRODUTOS), p=[0.28, 0.22, 0.22, 0.16, 0.12])
    produto, preco = PRODUTOS[categoria][sorteio.integers(3)]
    cliente = sorteio.choice(list(cidade_do_cliente))
    data = pd.Timestamp(sorteio.choice(dias, p=peso_dia / peso_dia.sum()))
    status = sorteio.choice(list(STATUS), p=[0.84, 0.11, 0.05])
    linhas.append({
        "pedido_id": 1000 + numero,
        "data": data.strftime("%d/%m/%Y" if sorteio.random() < 0.3 else "%Y-%m-%d"),
        "cliente_id": cliente,
        "cidade": cidade_do_cliente[cliente],
        "categoria": categoria,
        "produto": produto,
        "quantidade": sorteio.choice([1, 2, 3], p=[0.7, 0.22, 0.08]),
        "preco_unitario": preco,
        "status": sorteio.choice(STATUS[status]),
    })

vendas = pd.DataFrame(linhas)
vendas.loc[vendas.sample(6, random_state=1).index, "cidade"] = None
vendas.loc[vendas.sample(4, random_state=2).index, "preco_unitario"] = None
vendas = pd.concat([vendas, vendas.sample(25, random_state=3)]).sample(frac=1, random_state=4)
vendas.to_csv(Path(__file__).with_name("sales.csv"), index=False, encoding="utf-8")
print(f"sales.csv criado com {len(vendas)} linhas")
