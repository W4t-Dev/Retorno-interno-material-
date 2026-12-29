"""Lógica pura do dashboard de retorno interno (dados simulados).

Sem dependência de Streamlit: filtragem, métricas e séries dos gráficos
ficam aqui para poderem ser testadas isoladamente (ver tests/).
"""
import pandas as pd

PRECO_FICTICIO_T = 450  # R$/t de insumo externo evitado (valor simulado)
META_T = 1800           # meta fictícia de volume reaproveitado (t)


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
