"""Camada 4: a conversa com o modelo pelo OpenRouter, sem framework de agentes."""
import json
import os

from openai import APIConnectionError, APIError, AuthenticationError, OpenAI, RateLimitError

import ferramentas

MAX_RODADAS = 5

INSTRUCOES = """Você é o Data Pilot, um assistente que responde perguntas sobre as vendas de uma loja.
Regras:
- Todo número da resposta deve vir de uma ferramenta. Nunca calcule, estime ou invente valores.
- Copie os valores exatamente como a ferramenta devolveu.
- Se a pergunta pedir mais de um número, chame mais de uma ferramenta.
- Se nenhuma ferramenta responder à pergunta, diga isso e cite o que você consegue responder.
- Responda em português, em uma ou duas frases curtas.
Os dados vão de {inicio} a {fim}. Se a pessoa citar um mês sem dizer o ano, use {ano}."""


class ErroDoAgente(Exception):
    """Erro com uma mensagem pronta para mostrar na tela."""


def criar_cliente():
    chave = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not chave or chave == "sua_chave_aqui":
        raise ErroDoAgente("Configure a OPENROUTER_API_KEY no arquivo .env e reinicie o app.")
    endereco = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    return OpenAI(api_key=chave, base_url=endereco, timeout=60)


def perguntar(df, historico, cliente=None):
    """Responde à última pergunta do histórico. Devolve o texto e as ferramentas usadas."""
    cliente = cliente or criar_cliente()
    modelo = os.getenv("OPENROUTER_MODEL", "openrouter/free")
    inicio, fim = df["data"].min(), df["data"].max()
    instrucoes = INSTRUCOES.format(inicio=f"{inicio:%d/%m/%Y}", fim=f"{fim:%d/%m/%Y}", ano=fim.year)
    mensagens = [{"role": "system", "content": instrucoes}, *historico]
    usadas = []

    for _ in range(MAX_RODADAS):
        try:
            resposta = cliente.chat.completions.create(
                model=modelo, messages=mensagens, tools=ferramentas.montar_lista(df), temperature=0)
        except AuthenticationError:
            raise ErroDoAgente("O OpenRouter recusou a chave. Confira a OPENROUTER_API_KEY no .env.")
        except RateLimitError:
            raise ErroDoAgente("O limite do modelo gratuito foi atingido. Espere um pouco e tente de novo.")
        except APIConnectionError:
            raise ErroDoAgente("Não foi possível conectar ao OpenRouter. Confira a internet e tente de novo.")
        except APIError as erro:
            raise ErroDoAgente(f"O OpenRouter devolveu um erro: {erro.message}")
        if not resposta.choices:
            raise ErroDoAgente("O modelo não respondeu desta vez. Tente de novo.")

        mensagem = resposta.choices[0].message
        if not mensagem.tool_calls:
            if not (mensagem.content or "").strip():
                raise ErroDoAgente("O modelo devolveu uma resposta vazia. Tente de novo.")
            return mensagem.content.strip(), usadas

        # O modelo pediu ferramentas: o Python executa e devolve os resultados
        mensagens.append({"role": "assistant", "content": mensagem.content or "", "tool_calls": [
            {"id": chamada.id, "type": "function",
             "function": {"name": chamada.function.name, "arguments": chamada.function.arguments or "{}"}}
            for chamada in mensagem.tool_calls]})
        for chamada in mensagem.tool_calls:
            nome, argumentos = chamada.function.name, chamada.function.arguments
            resultado = ferramentas.executar(df, nome, argumentos)
            usadas.append({"ferramenta": nome, "parametros": argumentos or "{}", "retorno": resultado})
            mensagens.append({"role": "tool", "tool_call_id": chamada.id,
                              "content": json.dumps(resultado, ensure_ascii=False)})

    raise ErroDoAgente("O modelo chamou ferramentas demais sem concluir. Tente reformular a pergunta.")
