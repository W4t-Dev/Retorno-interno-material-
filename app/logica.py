"""Lógica pura do dashboard de retorno interno (dados simulados).

Sem dependência de Streamlit: filtragem, métricas e séries dos gráficos
ficam aqui para poderem ser testadas isoladamente (ver tests/).
"""
import pandas as pd

PRECO_FICTICIO_T = 450  # R$/t de insumo externo evitado (valor simulado)
META_T = 1800           # meta fictícia de volume reaproveitado (t)
LIMITE_CONFORMIDADE_PCT = 80.0  # abaixo disso a área precisa de atenção (simulado)


def preparar(df: pd.DataFrame) -> pd.DataFrame:
    """Garante coluna de mês (AAAA-MM) a partir da data."""
    df = df.copy()
    df["data"] = pd.to_datetime(df["data"])
    df["mes"] = df["data"].dt.to_period("M").astype(str)
    return df


def filtrar(df, areas=None, meses=None, destinos=None):
    """Filtra por área, mês e destino.

    None = sem filtro naquela dimensão; lista vazia = nada selecionado,
    ou seja, recorte vazio (é o que acontece ao desmarcar tudo no
    multiselect do dashboard).
    """
    resultado = df
    if areas is not None:
        resultado = resultado[resultado["area"].isin(areas)]
    if meses is not None:
        resultado = resultado[resultado["mes"].isin(meses)]
    if destinos is not None:
        resultado = resultado[resultado["destino"].isin(destinos)]
    return resultado


def metricas(df, preco_t=PRECO_FICTICIO_T, meta_t=META_T):
    """Indicadores do recorte; recorte vazio retorna zeros, sem quebrar."""
    reaproveitado = df[df["destino"] == "consumo_interno"]
    volume = float(reaproveitado["peso_t"].sum()) if len(df) else 0.0
    conformidade = float(df["conforme"].mean() * 100) if len(df) else 0.0
    return {
        "registros": int(len(df)),
        "volume_reaproveitado_t": volume,
        "economia_estimada_rs": volume * preco_t,
        "conformidade_pct": conformidade,
        "meta_pct": (100 * volume / meta_t) if meta_t else 0.0,
    }


def conformidade_mensal(df):
    """% de registros conformes na origem por mês, em ordem cronológica."""
    if not len(df):
        return pd.Series(dtype=float, name="conforme")
    return (df.groupby("mes")["conforme"].mean() * 100).sort_index()


def volume_reaproveitado_mensal(df):
    reaproveitado = df[df["destino"] == "consumo_interno"]
    if not len(reaproveitado):
        return pd.Series(dtype=float, name="peso_t")
    return reaproveitado.groupby("mes")["peso_t"].sum().sort_index()


def conformidade_por_area(df):
    if not len(df):
        return pd.Series(dtype=float, name="conforme")
    return (df.groupby("area")["conforme"].mean() * 100).sort_values(ascending=False)


def volume_por_destino(df):
    if not len(df):
        return pd.Series(dtype=float, name="peso_t")
    return df.groupby("destino")["peso_t"].sum()


def progresso_meta(df, meta_t=META_T):
    """Meta x realizado do volume reaproveitado (meta simulada).

    Retorna realizado, meta, % atingido (sem teto, para o texto) e
    quanto falta em toneladas (0 quando a meta já foi atingida).
    """
    reaproveitado = df[df["destino"] == "consumo_interno"] if len(df) else df
    realizado = float(reaproveitado["peso_t"].sum()) if len(reaproveitado) else 0.0
    percentual = (100 * realizado / meta_t) if meta_t else 0.0
    return {
        "realizado_t": realizado,
        "meta_t": float(meta_t),
        "percentual": percentual,
        "falta_t": max(0.0, float(meta_t) - realizado),
        "atingida": realizado >= meta_t if meta_t else False,
    }


def ranking_areas(df, limite_pct=LIMITE_CONFORMIDADE_PCT):
    """Ranking das áreas por conformidade na origem (dados simulados).

    Uma linha por área, ordenada da maior para a menor conformidade
    (desempate por volume reaproveitado), com volume total,
    reaproveitado e situação: "ok" ou "atenção" (abaixo do limite).
    """
    colunas = ["area", "registros", "conformidade_pct",
               "volume_reaproveitado_t", "volume_total_t", "situacao"]
    if not len(df):
        return pd.DataFrame(columns=colunas)
    linhas = []
    for area, grupo in df.groupby("area"):
        reaproveitado = grupo[grupo["destino"] == "consumo_interno"]
        conformidade = float(grupo["conforme"].mean() * 100)
        linhas.append({
            "area": area,
            "registros": int(len(grupo)),
            "conformidade_pct": conformidade,
            "volume_reaproveitado_t": float(reaproveitado["peso_t"].sum()),
            "volume_total_t": float(grupo["peso_t"].sum()),
            "situacao": "ok" if conformidade >= limite_pct else "atenção",
        })
    ranking = pd.DataFrame(linhas, columns=colunas)
    return ranking.sort_values(
        ["conformidade_pct", "volume_reaproveitado_t"], ascending=False
    ).reset_index(drop=True)


def formatar_numero_br(valor, casas_decimais=1):
    """Formata número no padrão brasileiro: milhar com ponto, decimal
    com vírgula. Ex.: 1202.4 -> "1.202,4"; 541058 -> "541.058".
    None/NaN viram "—" (para tabelas com lacuna)."""
    if valor is None:
        return "—"
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return "—"
    if numero != numero:  # NaN
        return "—"
    texto = f"{numero:,.{casas_decimais}f}"  # padrão americano: 1,202.4
    return texto.replace(",", "\0").replace(".", ",").replace("\0", ".")


def formatar_percentual_br(valor, casas_decimais=1):
    """Percentual brasileiro. Ex.: 66.8 -> "66,8%"."""
    if formatar_numero_br(valor, casas_decimais) == "—":
        return "—"
    return f"{formatar_numero_br(valor, casas_decimais)}%"


def formatar_moeda_br(valor, casas_decimais=0):
    """Moeda brasileira sem centavos por padrão. Ex.: 541058 -> "R$ 541.058"."""
    if formatar_numero_br(valor, casas_decimais) == "—":
        return "—"
    return f"R$ {formatar_numero_br(valor, casas_decimais)}"
