"""Dashboard do retorno interno de material (dados simulados).

Rode com: streamlit run app/dashboard.py
A lógica de filtragem/métricas fica em app/logica.py (testável) e a
persistência em app/banco.py (SQLite gerado do CSV simulado).
"""
import sys
from datetime import date
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
from banco import DESTINOS, carregar_registros, garantir_banco, inserir_registro  # noqa: E402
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

# No Streamlit Cloud o filesystem é efêmero: o banco SQLite é (re)gerado
# a partir do CSV versionado sempre que não existir.
caminho_banco = garantir_banco()
df = preparar(carregar_registros(caminho_banco))

aba_painel, aba_registro = st.tabs(["Painel", "Registrar entrega"])

with aba_painel:
    # --- Filtros (barra lateral) -------------------------------------------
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
    else:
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

with aba_registro:
    st.subheader("Registrar entrega de material")
    st.info(
        "Demonstração com dados simulados. O registro é gravado no banco "
        "SQLite do app e já entra nas métricas do Painel — mas, na nuvem "
        "(Streamlit Cloud), ele não persiste entre reinicializações do app."
    )
    with st.form("form_entrega"):
        data_entrega = st.date_input("Data da entrega", value=date.today())
        area = st.selectbox("Área que entregou", sorted(df["area"].unique()))
        material = st.selectbox("Material", sorted(df["material"].unique()))
        peso_t = st.number_input("Peso (t)", min_value=0.0, step=0.1, format="%.2f")
        conforme = st.checkbox("Separado corretamente na origem (conforme)", value=True)
        destino = st.selectbox(
            "Destino", DESTINOS,
            format_func=lambda d: {
                "consumo_interno": "Consumo interno (reaproveitado)",
                "descarte": "Descarte",
                "retrabalho": "Retrabalho (separar de novo)",
            }[d],
        )
        enviado = st.form_submit_button("Registrar entrega")

    if enviado:
        try:
            inserir_registro(
                {"data": data_entrega, "area": area, "material": material,
                 "peso_t": peso_t, "conforme": conforme, "destino": destino},
                caminho_banco=caminho_banco,
            )
        except ValueError as erro:
            st.error(str(erro))
        else:
            st.success("Entrega registrada! Veja o efeito nas métricas da aba Painel.")
            st.rerun()
