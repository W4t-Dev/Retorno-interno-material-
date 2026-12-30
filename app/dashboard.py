"""Dashboard do retorno interno de material (dados simulados).

Rode com: streamlit run app/dashboard.py
A lógica de filtragem/métricas fica em app/logica.py (testável) e a
persistência em app/banco.py (SQLite gerado do CSV simulado).
"""
import hashlib
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
from banco import (  # noqa: E402
    DESTINOS,
    carregar_registros,
    garantir_banco,
    inserir_registro,
    inserir_registros,
)
from planilha import (  # noqa: E402
    exportar_csv_bytes,
    exportar_excel_bytes,
    ler_planilha,
    modelo_planilha_bytes,
    validar_planilha,
)
from logica import (  # noqa: E402
    LIMITE_CONFORMIDADE_PCT,
    conformidade_mensal,
    filtrar,
    formatar_moeda_br,
    formatar_numero_br,
    formatar_percentual_br,
    metricas,
    preparar,
    progresso_meta,
    ranking_areas,
    volume_por_destino,
    volume_reaproveitado_mensal,
)

st.set_page_config(page_title="Retorno Interno de Material", layout="wide")

# --- Visual clean: navy / teal / dourado discreto, bom no celular ---------
st.markdown(
    """
    <style>
    .block-container {padding-top: 2rem; max-width: 1100px;}
    h1, h2, h3 {color: #16324f;}
    .subtitulo {color: #4a6572; font-size: 1.02rem; margin-top: -0.4rem;}
    .selo-simulado {
        display: inline-block; background: #fdf3d8; color: #7a5c00;
        border: 1px solid #e3c766; border-radius: 999px;
        padding: 0.15rem 0.7rem; font-size: 0.82rem; font-weight: 600;
    }
    .kpi-grid {display: flex; flex-wrap: wrap; gap: 0.8rem; margin: 1rem 0 0.4rem;}
    .kpi {
        flex: 1 1 150px; background: #ffffff; border: 1px solid #dbe6ec;
        border-top: 4px solid #1b7f79; border-radius: 12px;
        padding: 0.9rem 1rem; box-shadow: 0 1px 4px rgba(22,50,79,0.06);
    }
    .kpi.dourado {border-top-color: #c9a227;}
    .kpi .rotulo {color: #4a6572; font-size: 0.82rem; font-weight: 600;
        text-transform: uppercase; letter-spacing: 0.03em;}
    .kpi .valor {color: #16324f; font-size: 1.65rem; font-weight: 700; line-height: 1.25;}
    .kpi .detalhe {color: #6b8595; font-size: 0.82rem;}
    .meta-caixa {
        background: #f2f7f9; border: 1px solid #dbe6ec; border-radius: 12px;
        padding: 1rem 1.1rem; margin: 0.8rem 0 1.2rem;
    }
    .meta-barra {background: #dbe6ec; border-radius: 999px; height: 18px; overflow: hidden;}
    .meta-preenchimento {
        background: linear-gradient(90deg, #1b7f79, #25a39a);
        height: 100%; border-radius: 999px;
    }
    .meta-texto {color: #16324f; font-weight: 600; margin-bottom: 0.45rem;}
    .meta-detalhe {color: #4a6572; font-size: 0.9rem; margin-top: 0.45rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

def exibir_grafico_br(serie_ou_df, tipo="bar", titulo_y="", cor="#1b7f79",
                      cores=None, casas_decimais=1):
    """Gráfico (barra/linha) com eixo e tooltip em formato brasileiro.

    Aceita uma Series (uma série) ou um DataFrame longo com colunas
    "categoria", "serie" e "valor". O eixo usa labelExpr do Vega para
    trocar a vírgula de milhar por ponto; o tooltip mostra o valor já
    formatado em pt-BR (1.202,4). Os dados não são alterados.
    """
    if hasattr(serie_ou_df, "items") and not hasattr(serie_ou_df, "columns"):
        registros = [
            {"categoria": str(categoria), "valor": float(valor),
             "valor_fmt": formatar_numero_br(valor, casas_decimais)}
            for categoria, valor in serie_ou_df.items()
        ]
        tem_serie = False
    else:
        registros = [
            {"categoria": str(linha["categoria"]), "serie": str(linha["serie"]),
             "valor": float(linha["valor"]),
             "valor_fmt": formatar_numero_br(linha["valor"], casas_decimais)}
            for _, linha in serie_ou_df.iterrows()
        ]
        tem_serie = True
    marca = {"type": "line", "point": True, "strokeWidth": 2.5} if tipo == "line" \
        else {"type": "bar", "cornerRadiusEnd": 4}
    if not tem_serie:
        marca["color"] = cor
    codificacao = {
        "x": {"field": "categoria", "type": "nominal", "sort": None,
              "axis": {"title": None, "labelAngle": -30}},
        "y": {"field": "valor", "type": "quantitative",
              "axis": {"title": titulo_y,
                       "labelExpr": "replace(format(datum.value, ',.0f'), ',', '.')"}},
        "tooltip": [
            {"field": "categoria", "type": "nominal", "title": " "},
            {"field": "valor_fmt", "type": "nominal", "title": titulo_y},
        ],
    }
    if tem_serie:
        codificacao["color"] = {
            "field": "serie", "type": "nominal",
            "scale": {"range": cores or ["#1b7f79", "#c9a227"]},
            "legend": {"title": None, "orient": "top"},
        }
        codificacao["tooltip"].insert(
            1, {"field": "serie", "type": "nominal", "title": "Série"})
    especificacao = {
        "data": {"values": registros},
        "mark": marca,
        "encoding": codificacao,
        "height": 320,
        "config": {"view": {"stroke": None},
                   "axis": {"gridColor": "#e3edf2", "labelColor": "#4a6572",
                            "titleColor": "#4a6572"}},
    }
    st.vega_lite_chart(especificacao, use_container_width=True)


st.title("Retorno Interno de Material")
st.markdown(
    '<p class="subtitulo">Material que voltaria como descarte, reaproveitado '
    "no processo: volume, economia estimada e qualidade da separação por área.</p>"
    '<span class="selo-simulado">Dados simulados — projeto de portfólio</span>',
    unsafe_allow_html=True,
)

# No Streamlit Cloud o filesystem é efêmero: o banco SQLite é (re)gerado
# a partir do CSV versionado sempre que não existir.
caminho_banco = garantir_banco()
df = preparar(carregar_registros(caminho_banco))

aba_painel, aba_registro, aba_planilha = st.tabs(
    ["Painel", "Registrar entrega", "Importar / Exportar"]
)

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
    meta = progresso_meta(recorte)

    st.markdown(
        f"""
        <div class="kpi-grid">
          <div class="kpi"><div class="rotulo">Volume reaproveitado</div>
            <div class="valor">{formatar_numero_br(m['volume_reaproveitado_t'])} t</div>
            <div class="detalhe">retornou ao consumo interno</div></div>
          <div class="kpi dourado"><div class="rotulo">Economia estimada</div>
            <div class="valor">{formatar_moeda_br(m['economia_estimada_rs'])}</div>
            <div class="detalhe">insumo externo evitado (simulado)</div></div>
          <div class="kpi"><div class="rotulo">Conformidade na origem</div>
            <div class="valor">{formatar_percentual_br(m['conformidade_pct'])}</div>
            <div class="detalhe">separado corretamente na área</div></div>
          <div class="kpi"><div class="rotulo">Registros</div>
            <div class="valor">{formatar_numero_br(m['registros'], 0)}</div>
            <div class="detalhe">entregas no recorte selecionado</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # --- Meta x realizado ---------------------------------------------------
    largura = min(meta["percentual"], 100.0)
    if meta["atingida"]:
        detalhe_meta = "Meta simulada atingida no recorte selecionado."
    else:
        detalhe_meta = (
            f"Faltam {formatar_numero_br(meta['falta_t'])} t para atingir a meta simulada "
            f"de {formatar_numero_br(meta['meta_t'], 0)} t."
        )
    st.markdown(
        f"""
        <div class="meta-caixa">
          <div class="meta-texto">Meta de reaproveitamento: {formatar_percentual_br(meta['percentual'])} atingido
            ({formatar_numero_br(meta['realizado_t'])} t de {formatar_numero_br(meta['meta_t'], 0)} t)</div>
          <div class="meta-barra"><div class="meta-preenchimento" style="width:{largura:.1f}%"></div></div>
          <div class="meta-detalhe">{detalhe_meta}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if recorte.empty:
        st.warning("Nenhum registro para os filtros selecionados. Ajuste área, período ou destino na barra lateral.")
    else:
        st.subheader("Evolução da conformidade na origem (% conforme por mês)")
        evolucao = conformidade_mensal(recorte)
        dados_evolucao = [
            {"categoria": mes, "serie": "Conformidade (%)", "valor": valor}
            for mes, valor in evolucao.items()
        ] + [
            {"categoria": mes, "serie": "Meta (%)", "valor": 90.0}
            for mes in evolucao.index
        ]
        exibir_grafico_br(pd.DataFrame(dados_evolucao), tipo="line",
                          titulo_y="Conformidade (%)",
                          cores=["#1b7f79", "#c9a227"])

        st.subheader("Volume reaproveitado por mês (t)")
        exibir_grafico_br(volume_reaproveitado_mensal(recorte),
                          titulo_y="Volume (t)", cor="#1b7f79")

        # --- Ranking de áreas ----------------------------------------------
        st.subheader("Ranking de áreas — conformidade na origem")
        ranking = ranking_areas(recorte)
        exibir_grafico_br(
            ranking.set_index("area")["conformidade_pct"],
            titulo_y="Conformidade (%)", cor="#16324f",
        )
        tabela = ranking.copy()
        tabela["Situação"] = tabela["situacao"].map(
            {"ok": "● ok", "atenção": "● atenção"}
        )
        tabela = tabela.rename(columns={
            "area": "Área",
            "registros": "Entregas",
            "conformidade_pct": "Conformidade (%)",
            "volume_reaproveitado_t": "Reaproveitado (t)",
            "volume_total_t": "Volume total (t)",
        })[["Área", "Entregas", "Conformidade (%)",
            "Reaproveitado (t)", "Volume total (t)", "Situação"]]
        st.dataframe(
            tabela.style.format({
                "Entregas": lambda v: formatar_numero_br(v, 0),
                "Conformidade (%)": lambda v: formatar_numero_br(v),
                "Reaproveitado (t)": lambda v: formatar_numero_br(v),
                "Volume total (t)": lambda v: formatar_numero_br(v),
            }).apply(
                lambda linha: [
                    "background-color: #fdf3d8" if linha["Situação"].endswith("atenção") else ""
                ] * len(linha),
                axis=1,
            ),
            use_container_width=True, hide_index=True,
        )
        atencao = ranking[ranking["situacao"] == "atenção"]["area"].tolist()
        if atencao:
            st.caption(
                f"Áreas abaixo de {formatar_percentual_br(LIMITE_CONFORMIDADE_PCT, 0)} de conformidade "
                f"(precisam de atenção): {', '.join(atencao)}."
            )
        else:
            st.caption(f"Todas as áreas acima de {formatar_percentual_br(LIMITE_CONFORMIDADE_PCT, 0)} de conformidade no recorte.")

        st.subheader("Destino do material (t)")
        exibir_grafico_br(volume_por_destino(recorte),
                          titulo_y="Volume (t)", cor="#c9a227")

        st.subheader("Registros recentes")
        recentes = recorte.sort_values("data", ascending=False).head(20)
        st.dataframe(
            recentes.style.format(
                {"peso_t": lambda v: formatar_numero_br(v, 2)}),
            use_container_width=True,
        )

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

with aba_planilha:
    st.subheader("Importar planilha de entregas")
    st.info(
        "Demonstração com dados simulados. Os registros importados entram "
        "no banco SQLite do app e já refletem nos KPIs, gráficos, ranking "
        "e meta da aba Painel — mas, na nuvem (Streamlit Cloud), eles não "
        "persistem entre reinicializações do app. Não envie dados reais."
    )
    st.markdown(
        "1. Baixe o modelo, preencha com as entregas e salve.  \n"
        "2. Envie o arquivo (.xlsx ou .csv) aqui embaixo.  \n"
        "3. Confira a prévia — linhas com problema são apontadas e ficam "
        "de fora — e confirme a importação."
    )
    st.download_button(
        "Baixar modelo de planilha (.xlsx)",
        data=modelo_planilha_bytes(),
        file_name="modelo-retorno-interno.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

    arquivo = st.file_uploader(
        "Enviar planilha preenchida", type=["xlsx", "csv"],
        help="Colunas: data, area, material, peso_t, conforme, destino.",
    )
    if arquivo is not None:
        conteudo = arquivo.getvalue()
        assinatura = hashlib.sha256(conteudo).hexdigest()
        ja_importado = st.session_state.get("planilha_importada") == assinatura
        try:
            validos, invalidos = validar_planilha(
                ler_planilha(conteudo, arquivo.name)
            )
        except ValueError as erro:
            st.error(str(erro))
        else:
            st.markdown(
                f"**Prévia:** {formatar_numero_br(len(validos), 0)} registro(s) "
                f"pronto(s) para importar, "
                f"{formatar_numero_br(len(invalidos), 0)} linha(s) com problema."
            )
            if validos:
                previa = pd.DataFrame(validos)
                previa["data"] = pd.to_datetime(previa["data"]).dt.strftime("%d/%m/%Y")
                previa["conforme"] = previa["conforme"].map({True: "sim", False: "não"})
                previa["destino"] = previa["destino"].str.replace("_", " ")
                st.dataframe(
                    previa.style.format(
                        {"peso_t": lambda v: formatar_numero_br(v, 2)}),
                    use_container_width=True, hide_index=True,
                )
            if invalidos:
                st.warning("Linhas que ficarão de fora (corrija e reenvie se quiser):")
                st.dataframe(
                    pd.DataFrame(invalidos).rename(
                        columns={"linha": "Linha", "motivo": "Motivo"}),
                    use_container_width=True, hide_index=True,
                )
            if ja_importado:
                st.success(
                    "Este arquivo já foi importado nesta sessão. "
                    "Veja o efeito na aba Painel."
                )
            elif validos and st.button(
                f"Confirmar importação de {len(validos)} registro(s)",
                type="primary",
            ):
                try:
                    total = inserir_registros(validos, caminho_banco=caminho_banco)
                except ValueError as erro:
                    st.error(str(erro))
                else:
                    st.session_state["planilha_importada"] = assinatura
                    st.success(
                        f"{total} registro(s) importado(s)! "
                        "Veja o efeito nos KPIs e gráficos da aba Painel."
                    )
                    st.rerun()

    st.divider()
    st.subheader("Exportar dados filtrados")
    st.markdown(
        f"Baixa os **{formatar_numero_br(len(recorte), 0)} registro(s)** do "
        "recorte selecionado nos filtros da aba Painel (área, período e "
        "destino), já em formato brasileiro. O arquivo exportado pode ser "
        "reimportado aqui mesmo."
    )
    nome_base = f"retorno-interno_{date.today().isoformat()}"
    coluna_csv, coluna_excel = st.columns(2)
    with coluna_csv:
        st.download_button(
            "Baixar CSV",
            data=exportar_csv_bytes(recorte),
            file_name=f"{nome_base}.csv",
            mime="text/csv",
            disabled=recorte.empty,
        )
    with coluna_excel:
        st.download_button(
            "Baixar Excel (.xlsx)",
            data=exportar_excel_bytes(recorte),
            file_name=f"{nome_base}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            disabled=recorte.empty,
        )
    if recorte.empty:
        st.caption("Nenhum registro no recorte atual — ajuste os filtros para exportar.")
