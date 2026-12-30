"""Testes sem internet: rode com python -m pytest"""
import json
from types import SimpleNamespace

import pandas as pd
import pytest

import agente
import ferramentas
import metricas as m
from limpeza import limpar


@pytest.fixture
def vendas():
    linhas = [
        # pedido, data, cliente, cidade, categoria, produto, quantidade, preço, status
        (1, "2025-01-10", "A", "Recife", "Casa", "Cafeteira", 2, 100.0, "Concluído"),
        (1, "10/01/2025", "A", "Recife", "Casa", "Cafeteira", 2, 100.0, " concluido"),  # repetida
        (2, "15/02/2025", "A", "Recife", "Livros", "Romance", 1, 50.0, "CONCLUÍDO"),
        (3, "2025-02-28", "B", None, "Casa", "Luminária", 1, 150.0, "Concluído"),
        (4, "2025-03-01", "C", "Curitiba", "Casa", "Luminária", 1, 999.0, "cancelado "),
        (5, "2025-03-02", "D", "Curitiba", "Casa", "Luminária", 1, None, "Concluído"),  # sem preço
    ]
    colunas = ["pedido_id", "data", "cliente_id", "cidade", "categoria", "produto", "quantidade", "preco_unitario", "status"]
    return limpar(pd.DataFrame(linhas, columns=colunas))


def test_limpeza(vendas):
    assert len(vendas) == 4
    assert set(vendas["status"]) == {"Concluído", "Cancelado"}
    assert vendas["data"].notna().all()


def test_metricas(vendas):
    assert m.receita_total(vendas) == 400
    assert m.total_pedidos(vendas) == 3
    assert m.ticket_medio(vendas) == 133.33
    assert m.clientes_unicos(vendas) == 2
    assert m.receita_media_por_cliente(vendas) == 200
    assert m.taxa_cancelamento(vendas) == 25


def test_ferramenta_com_periodo_inclui_o_ultimo_dia(vendas):
    argumentos = '{"data_inicio": "2025-02-01", "data_fim": "2025-02-28"}'
    assert ferramentas.executar(vendas, "receita_total", argumentos)["resultado"] == "R$ 200,00"


@pytest.mark.parametrize("nome, argumentos", [
    ("nao_existe", "{}"), ("receita_total", '{"categoria": "Carros"}'),
    ("receita_total", '{"data_inicio": "ontem"}'), ("receita_total", "{quebrado"), ("receita_total", "[1]"),
])
def test_pedido_invalido_vira_mensagem_de_erro(vendas, nome, argumentos):
    assert "erro" in ferramentas.executar(vendas, nome, argumentos)


def test_todas_as_ferramentas_funcionam(vendas):
    for ferramenta in ferramentas.montar_lista(vendas):
        retorno = ferramentas.executar(vendas, ferramenta["function"]["name"], "{}")
        assert "resultado" in retorno
        json.dumps(retorno)


def test_agente_usa_o_numero_calculado_pelo_python(vendas):
    """Um modelo falso pede uma ferramenta e repete o valor que recebeu."""
    def create(messages, **_):
        if messages[-1]["role"] == "tool":
            valor = json.loads(messages[-1]["content"])["resultado"]
            mensagem = SimpleNamespace(content=f"A receita foi {valor}.", tool_calls=None)
        else:
            funcao = SimpleNamespace(name="receita_total", arguments="{}")
            mensagem = SimpleNamespace(content=None, tool_calls=[SimpleNamespace(id="1", function=funcao)])
        return SimpleNamespace(choices=[SimpleNamespace(message=mensagem)])

    cliente = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    texto, usadas = agente.perguntar(vendas, [{"role": "user", "content": "Qual a receita?"}], cliente)
    assert m.em_reais(m.receita_total(vendas)) in texto
    assert usadas[0]["ferramenta"] == "receita_total"
