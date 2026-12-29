"""Dashboard do retorno interno de material (dados simulados).

Rode com: streamlit run app/dashboard.py
"""
from pathlib import Path

import pandas as pd
import streamlit as st

PRECO_FICTICIO_T = 450  # R$/t de insumo externo evitado (valor simulado)
META_T = 1800           # meta fictícia de volume reaproveitado (t)

st.set_page_config(page_title="Retorno Interno de Material", layout="wide")
st.title("Retorno Interno de Material")
st.caption("Dashboard de acompanhamento — dados simulados para portfólio.")

caminho = Path(__file__).resolve().parent.parent / "dados" / "registros_simulados.csv"
df = pd.read_csv(caminho, parse_dates=["data"])
df["mes"] = df["data"].dt.to_period("M").astype(str)

reaproveitado = df[df["destino"] == "consumo_interno"]
volume_total = reaproveitado["peso_t"].sum()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Volume reaproveitado (t)", f"{volume_total:,.1f}")
col2.metric("Economia estimada (R$)", f"{volume_total * PRECO_FICTICIO_T:,.0f}")
col3.metric("Conformidade na origem (%)", f"{100 * df['conforme'].mean():.1f}")
col4.metric("Meta atingida (%)", f"{100 * volume_total / META_T:.1f}")

st.subheader("Volume reaproveitado por mês (t)")
st.bar_chart(reaproveitado.groupby("mes")["peso_t"].sum())

st.subheader("Conformidade da separação por área (%)")
conformidade = (df.groupby("area")["conforme"].mean() * 100).sort_values(ascending=False)
st.bar_chart(conformidade)

st.subheader("Destino do material (t)")
st.bar_chart(df.groupby("destino")["peso_t"].sum())

st.subheader("Registros recentes")
st.dataframe(df.sort_values("data", ascending=False).head(20), use_container_width=True)
