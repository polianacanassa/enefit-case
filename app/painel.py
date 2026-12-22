"""Painel Streamlit: previsto contra real, MAE e erro em euros, modelo contra linha de base.

Lê `resultados/previsoes_*.parquet` (pasta em RESULTADOS_DIR, padrão `resultados`). Sem credenciais e sem banco.
"""
from __future__ import annotations

import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dados_painel as dp  # noqa: E402

PASTA = os.environ.get("RESULTADOS_DIR", "resultados")

st.set_page_config(page_title="Enefit · previsão de prosumidores", layout="wide")
st.title("Enefit · previsto contra real")

fontes = dp.listar_fontes(PASTA)
if not fontes:
    st.info(
        f"Ainda não há `previsoes_*.parquet` em `{PASTA}`. O serviço `job` baixa os dados e gera a linha de base; "
        "recarregue esta página quando ele terminar."
    )
    st.stop()


@st.cache_data
def _ler(caminho: str, mtime: float):
    return dp.carregar(caminho)


try:
    dfs = {n: _ler(str(p), p.stat().st_mtime) for n, p in fontes.items()}
except Exception as e:  # arquivo ainda sendo gravado pelo job, ou fora do formato
    st.warning(f"Não consegui ler os resultados agora ({type(e).__name__}). Recarregue em instantes.")
    st.stop()
base = next(iter(dfs.values()))

with st.sidebar:
    st.header("Filtros")
    nome = st.selectbox("Fonte das previsões", list(dfs), index=list(dfs).index("modelo") if "modelo" in dfs else 0)
    todos = sorted(base["condado"].unique())
    condados = st.multiselect("Condado", todos, default=todos)
    segs = sorted({(int(a), int(b)) for a, b in base[["is_business", "product_type"]].drop_duplicates().itertuples(index=False)})
    rot = {dp.rotulo_segmento(*s): s for s in segs}
    escolhidos = st.multiselect("Segmento", list(rot), default=list(rot))
    tipo = st.radio("Consumo ou produção", ["Os dois", "Consumo", "Produção"], horizontal=True)
    consumo = {"Os dois": None, "Consumo": 1, "Produção": 0}[tipo]
    dmin, dmax = dfs[nome]["data"].min().date(), dfs[nome]["data"].max().date()  # o período é o da fonte escolhida
    periodo = st.date_input("Período", (dmin, dmax), min_value=dmin, max_value=dmax)
    st.caption(f"A fonte {nome} cobre de {dmin:%d/%m/%Y} a {dmax:%d/%m/%Y}.")

inicio, fim = (periodo[0], periodo[-1]) if isinstance(periodo, (list, tuple)) and periodo else (dmin, dmax)
args = dict(condados=condados, segmentos=[rot[r] for r in escolhidos], consumo=consumo, inicio=inicio, fim=fim)
sel = dp.filtrar(dfs[nome], **args)

m = dp.metricas(sel)
if m["n"] == 0:
    st.warning("Nenhuma linha com esses filtros.")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c1.metric("MAE (kWh)", f"{m['mae_kwh']:,.2f}")
c2.metric("Erro em € (total)", f"{m['erro_eur_total']:,.0f}")
c3.metric("Erro em € (sem a hora de 4.000 €/MWh)", f"{m['erro_eur_total_sem_pico']:,.0f}")
c4.metric("Linhas", f"{m['n']:,}")
if m["n_sem_preco"]:
    st.caption(f"{m['n_sem_preco']:,} linhas sem preço ficam fora do erro em euros.")
if m["n_sem_real"]:
    st.caption(f"{m['n_sem_real']:,} linhas sem valor real ficam fora do MAE e do erro em euros.")
st.caption("Erro em € = |erro em kWh| × preço (€/MWh) ÷ 1000; com preço negativo o erro sai negativo (custo líquido).")

st.subheader("Previsto contra real (kWh somados)")
st.line_chart(dp.serie_previsto_real(sel))

if len(dfs) > 1:
    st.subheader("Comparação entre fontes (nas linhas em comum)")
    st.dataframe(dp.comparar({n: dp.filtrar(d, **args) for n, d in dfs.items()}))
