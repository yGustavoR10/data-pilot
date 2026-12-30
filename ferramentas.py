"""Camada 3: as funções que o modelo pode chamar.

O modelo só escolhe o nome e os parâmetros. Quem executa e calcula é o Python.
"""
import json
from datetime import date

import metricas as m


def _reais(funcao):
    return lambda df: m.em_reais(funcao(df))


def _receita_por_mes(df):
    return {linha.mes: m.em_reais(linha.receita) for linha in m.receita_por_mes(df).itertuples()}


def _cidades(df, quantidade=5):
    quantidade = min(max(int(quantidade), 1), 20)
    return {linha.cidade: m.em_reais(linha.receita)
            for linha in m.cidades_que_mais_vendem(df, quantidade).itertuples()}


# nome -> (função, descrição que o modelo lê para decidir)
FERRAMENTAS = {
    "receita_total": (_reais(m.receita_total),
        "Receita total (faturamento, quanto a loja vendeu em reais) dos pedidos concluídos."),
    "total_pedidos": (m.total_pedidos,
        "Quantidade de pedidos concluídos. Use para 'quantos pedidos' ou 'quantas vendas'."),
    "ticket_medio": (_reais(m.ticket_medio),
        "Ticket médio: valor médio por PEDIDO concluído. Não use para média por cliente."),
    "clientes_unicos": (m.clientes_unicos,
        "Quantidade de clientes diferentes que tiveram pedido concluído."),
    "receita_media_por_cliente": (_reais(m.receita_media_por_cliente),
        "Receita média por CLIENTE: quanto cada cliente gastou, em média, somando todos os seus pedidos."),
    "taxa_cancelamento": (lambda df: m.em_percentual(m.taxa_cancelamento(df)),
        "Percentual de pedidos cancelados sobre todos os pedidos feitos."),
    "receita_por_mes": (_receita_por_mes,
        "Receita de cada mês. Use para evolução, comparação entre meses, melhor ou pior mês."),
    "cidades_que_mais_vendem": (_cidades,
        "Ranking das cidades com maior receita, da maior para a menor."),
}


def montar_lista(df):
    """Lista de ferramentas no formato que o OpenRouter espera."""
    lista = []
    for nome, (_, descricao) in FERRAMENTAS.items():
        parametros = {
            "categoria": {"type": "string", "enum": sorted(df["categoria"].unique()),
                          "description": "Só esta categoria. Omita para considerar todas."},
            "data_inicio": {"type": "string", "description": "Primeiro dia do período, no formato AAAA-MM-DD. Omita se não houver período."},
            "data_fim": {"type": "string", "description": "Último dia do período, incluído, no formato AAAA-MM-DD. Omita se não houver período."},
        }
        if nome == "cidades_que_mais_vendem":
            parametros["quantidade"] = {"type": "integer", "description": "Quantas cidades mostrar. Padrão: 5."}
        lista.append({"type": "function", "function": {
            "name": nome, "description": descricao,
            "parameters": {"type": "object", "properties": parametros, "required": []}}})
    return lista


def executar(df, nome, argumentos):
    """Executa a ferramenta pedida. Em caso de erro, devolve uma mensagem que o modelo consegue ler."""
    if nome not in FERRAMENTAS:
        return {"erro": f"A ferramenta '{nome}' não existe."}
    try:
        argumentos = json.loads(argumentos or "{}") or {}
        if not isinstance(argumentos, dict):
            raise ValueError("os parâmetros precisam ser um objeto JSON")
        # O modelo às vezes manda parâmetros vazios em vez de omitir
        argumentos = {chave: valor for chave, valor in argumentos.items() if valor not in (None, "")}

        categoria = argumentos.pop("categoria", None)
        if categoria and categoria not in set(df["categoria"]):
            raise ValueError(f"categoria inválida; use uma destas: {', '.join(sorted(df['categoria'].unique()))}")
        inicio, fim = (date.fromisoformat(argumentos[chave]) if chave in argumentos else None
                       for chave in ("data_inicio", "data_fim"))
        if inicio and fim and inicio > fim:
            raise ValueError("data_inicio é depois de data_fim")
        extras = {"quantidade": argumentos["quantidade"]} if (
            nome == "cidades_que_mais_vendem" and "quantidade" in argumentos) else {}

        dados = m.filtrar(df, categoria, inicio, fim)
        if dados.empty:
            return {"aviso": "Não há pedidos com esses filtros."}
        funcao, _ = FERRAMENTAS[nome]
        return {"resultado": funcao(dados, **extras), "categoria": categoria or "todas",
                "periodo": f"{inicio or 'início dos dados'} até {fim or 'fim dos dados'}"}
    except (ValueError, TypeError) as erro:
        return {"erro": str(erro)}
