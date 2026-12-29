"""Dashboard do retorno interno de material (dados simulados).

Rode com: streamlit run app/dashboard.py
A lógica de filtragem/métricas fica em app/logica.py (testável).
"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
from logica import (  # noqa: E402
    conformidade_mensal,
    conformidade_por_area,
    filtrar,
    metricas,
    preparar,
    volume_por_destino,
    volume_reaproveitado_mensal,
)

st.set_page_config(page_title="Retorno Interno de Material", layout="wide")
st.title("Retorno Interno de Material")
st.caption("Dashboard de acompanhamento — dados simulados para portfólio.")

caminho = Path(__file__).resolve().parent.parent / "dados" / "registros_simulados.csv"
df = preparar(pd.read_csv(caminho))

# --- Filtros (barra lateral) -------------------------------------------------
st.sidebar.header("Filtros")
areas = st.sidebar.multiselect(
    "Área", sorted(df["area"].unique()), default=sorted(df["area"].unique())
)
meses_disponiveis = sorted(df["mes"].unique())
meses = st.sidebar.multiselect("Período (mês)", meses_disponiveis, default=meses_disponiveis)
destinos = st.sidebar.multiselect(
    "Destino", sorted(df["destino"].unique()), default=sorted(df["destino"].unique())
)

recorte = filtrar(df, areas=areas, meses=meses, destinos=destinos)
m = metricas(recorte)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Volume reaproveitado (t)", f"{m['volume_reaproveitado_t']:,.1f}")
col2.metric("Economia estimada (R$)", f"{m['economia_estimada_rs']:,.0f}")
col3.metric("Conformidade na origem (%)", f"{m['conformidade_pct']:.1f}")
col4.metric("Meta atingida (%)", f"{m['meta_pct']:.1f}")
st.caption(f"{m['registros']} registros no recorte selecionado.")

if recorte.empty:
    st.warning("Nenhum registro para os filtros selecionados. Ajuste área, período ou destino na barra lateral.")
    st.stop()

st.subheader("Evolução da conformidade na origem (% conforme por mês)")
evolucao = conformidade_mensal(recorte).rename("Conformidade (%)").to_frame()
evolucao["Meta (%)"] = 90
st.line_chart(evolucao)

st.subheader("Volume reaproveitado por mês (t)")
st.bar_chart(volume_reaproveitado_mensal(recorte))

st.subheader("Conformidade da separação por área (%)")
st.bar_chart(conformidade_por_area(recorte))

st.subheader("Destino do material (t)")
st.bar_chart(volume_por_destino(recorte))

st.subheader("Registros recentes")
st.dataframe(recorte.sort_values("data", ascending=False).head(20), use_container_width=True)
