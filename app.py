"""Data Pilot: painel de vendas e conversa com os dados. Rode com: streamlit run app.py"""
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

import metricas as m
from agente import ErroDoAgente, perguntar
from limpeza import carregar

load_dotenv()
st.set_page_config(page_title="Data Pilot", page_icon="📊", layout="wide")

AZUL = "#2a6fbb"
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
EXEMPLOS = ["Qual foi a receita total?", "Quanto cada cliente gastou em média?",
            "Quais as 3 cidades que mais venderam no primeiro semestre?"]


@st.cache_data
def ler_dados():
    return carregar()


def mostrar_painel(df):
    st.title("Painel de vendas")
    col_categoria, col_inicio, col_fim = st.columns(3)
    categoria = col_categoria.selectbox("Categoria", ["Todas", *sorted(df["categoria"].unique())])
    primeiro, ultimo = df["data"].min().date(), df["data"].max().date()
    inicio = col_inicio.date_input("De", primeiro, min_value=primeiro, max_value=ultimo, format="DD/MM/YYYY")
    fim = col_fim.date_input("Até", ultimo, min_value=primeiro, max_value=ultimo, format="DD/MM/YYYY")

    dados = m.filtrar(df, None if categoria == "Todas" else categoria, inicio, fim)
    if m.concluidos(dados).empty:
        st.info("Não há pedidos concluídos com esses filtros.")
        return

    cards = [
        ("Receita total", m.em_reais(m.receita_total(dados))),
        ("Pedidos concluídos", m.total_pedidos(dados)),
        ("Ticket médio", m.em_reais(m.ticket_medio(dados))),
        ("Clientes únicos", m.clientes_unicos(dados)),
        ("Receita média por cliente", m.em_reais(m.receita_media_por_cliente(dados))),
        ("Taxa de cancelamento", m.em_percentual(m.taxa_cancelamento(dados))),
    ]
    for linha in (cards[:3], cards[3:]):
        for coluna, (titulo, valor) in zip(st.columns(3), linha):
            coluna.metric(titulo, valor, border=True)

    por_mes = m.receita_por_mes(dados)
    por_mes["rotulo"] = [f"{MESES[int(mes[5:]) - 1]}/{mes[2:4]}" for mes in por_mes["mes"]]
    grafico = px.bar(por_mes, x="rotulo", y="receita", title="Receita por mês",
                     labels={"rotulo": "", "receita": "Receita (R$)"}, color_discrete_sequence=[AZUL])
    grafico.update_traces(hovertemplate="%{x}: R$ %{y:,.2f}<extra></extra>")
    grafico.update_layout(separators=",.", yaxis_tickformat=",.0f")

    cidades = m.cidades_que_mais_vendem(dados).iloc[::-1]
    ranking = px.bar(cidades, x="receita", y="cidade", orientation="h", title="Cidades que mais vendem",
                     labels={"receita": "Receita (R$)", "cidade": ""}, color_discrete_sequence=[AZUL])
    ranking.update_traces(hovertemplate="%{y}: R$ %{x:,.2f}<extra></extra>")
    ranking.update_layout(separators=",.", xaxis_tickformat=",.0f")

    col_mes, col_cidade = st.columns([3, 2])
    col_mes.plotly_chart(grafico)
    col_cidade.plotly_chart(ranking)


def mostrar_mensagem(mensagem):
    with st.chat_message(mensagem["role"]):
        # O Streamlit trata $ como fórmula, então "R$" precisa de escape
        st.markdown(mensagem["content"].replace("$", "\\$"))
        if mensagem["role"] == "user":
            return
        if mensagem["usadas"]:
            with st.expander("Ferramentas usadas: " + ", ".join(u["ferramenta"] for u in mensagem["usadas"])):
                st.json(mensagem["usadas"])
        elif any(letra.isdigit() for letra in mensagem["content"]):
            st.warning("Nenhuma ferramenta foi usada nesta resposta. Confira os números no painel.")


def mostrar_conversa(df):
    st.title("Converse com os dados")
    st.caption("O Python calcula, a IA só explica. Abra \"Ferramentas usadas\" para conferir a origem de cada número.")
    conversa = st.session_state.setdefault("conversa", [])

    pergunta = None
    if not conversa:
        for coluna, exemplo in zip(st.columns(len(EXEMPLOS)), EXEMPLOS):
            if coluna.button(exemplo):
                pergunta = exemplo
    pergunta = st.chat_input("Pergunte sobre as vendas") or pergunta

    for mensagem in conversa:
        mostrar_mensagem(mensagem)
    if not pergunta:
        return

    nova = {"role": "user", "content": pergunta}
    mostrar_mensagem(nova)
    historico = [{"role": msg["role"], "content": msg["content"]} for msg in [*conversa, nova]]
    try:
        with st.spinner("Consultando os dados..."):
            texto, usadas = perguntar(df, historico[-10:])
    except ErroDoAgente as erro:
        st.error(str(erro))
        return
    conversa += [nova, {"role": "assistant", "content": texto, "usadas": usadas}]
    st.rerun()


dados = ler_dados()
st.sidebar.title("📊 Data Pilot")
menu = st.sidebar.radio("Menu", ["Painel", "Conversa"])
if menu == "Painel":
    mostrar_painel(dados)
else:
    mostrar_conversa(dados)
