"""Importação e exportação de planilha (Excel/CSV) — dados simulados.

Sem dependência de Streamlit: leitura, validação linha a linha, modelo
para baixar e exportação do recorte filtrado ficam aqui para serem
testados isoladamente (ver tests/test_planilha.py).

Colunas da planilha (mesmo schema do banco/CSV simulado):
    data, area, material, peso_t, conforme, destino

A importação é tolerante com o jeito que a planilha costuma vir do
Excel brasileiro: separador ";" no CSV, vírgula decimal no peso
("4,5" ou "1.234,56"), data em dd/mm/aaaa, conforme como sim/não e
destino escrito por extenso ("consumo interno").
"""
import io
import re
import unicodedata
from datetime import date, datetime

import pandas as pd

COLUNAS = ["data", "area", "material", "peso_t", "conforme", "destino"]
DESTINOS = ("consumo_interno", "descarte", "retrabalho")
PESO_MAXIMO_T = 100  # mesmo limite do formulário (app/banco.py)

# Cabeçalhos aceitos (sem acento, minúsculos) -> coluna do schema.
_ALIASES = {
    "data": "data",
    "area": "area",
    "material": "material",
    "tipo": "material",
    "peso": "peso_t",
    "peso_t": "peso_t",
    "peso (t)": "peso_t",
    "peso_toneladas": "peso_t",
    "conforme": "conforme",
    "conformidade": "conforme",
    "separado corretamente": "conforme",
    "destino": "destino",
}

_CONFORME_VERDADEIRO = {"1", "sim", "s", "true", "verdadeiro", "conforme", "ok"}
_CONFORME_FALSO = {"0", "nao", "n", "false", "falso", "nao conforme", "inconforme"}


def _normalizar(texto):
    """Minúsculas, sem acento e com espaços simples: 'Área  1' -> 'area 1'."""
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texto.strip().lower())


def _vazio(valor):
    return valor is None or (isinstance(valor, float) and valor != valor) \
        or str(valor).strip() == ""


def _interpretar_data(valor):
    """date/datetime ou texto dd/mm/aaaa, aaaa-mm-dd, dd-mm-aaaa -> date."""
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    texto = str(valor or "").strip()
    for formato in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            continue
    return None


def _interpretar_peso(valor):
    """Número ou texto brasileiro ('4,5', '1.234,56', '4.5') -> float."""
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return float(valor)
    texto = str(valor or "").strip().replace(" ", "")
    if not texto:
        return None
    if "," in texto:  # vírgula decimal; ponto, se houver, é milhar
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return None


def _interpretar_conforme(valor):
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, (int, float)) and valor in (0, 1):
        return bool(valor)
    texto = _normalizar(valor)
    if texto in _CONFORME_VERDADEIRO:
        return True
    if texto in _CONFORME_FALSO:
        return False
    return None


def _interpretar_destino(valor):
    texto = _normalizar(valor).replace(" ", "_")
    return texto if texto in DESTINOS else None


def ler_planilha(conteudo, nome_arquivo):
    """Lê os bytes de um .xlsx ou .csv e devolve o DataFrame cru.

    Levanta ValueError com mensagem amigável se o arquivo não puder
    ser lido ou não for Excel/CSV.
    """
    nome = str(nome_arquivo or "").lower()
    try:
        if nome.endswith(".xlsx"):
            return pd.read_excel(io.BytesIO(conteudo), dtype=object)
        if nome.endswith(".csv"):
            for codificacao in ("utf-8-sig", "latin-1"):
                try:
                    return pd.read_csv(
                        io.BytesIO(conteudo), dtype=object,
                        sep=None, engine="python", encoding=codificacao,
                        keep_default_na=False,
                    )
                except UnicodeDecodeError:
                    continue
            raise ValueError("Não consegui ler o CSV (codificação desconhecida).")
    except ValueError:
        raise
    except Exception as erro:  # arquivo corrompido, planilha vazia etc.
        raise ValueError(
            "Não consegui ler esse arquivo. Confira se é um Excel (.xlsx) "
            "ou CSV válido, com os cabeçalhos na primeira linha."
        ) from erro
    raise ValueError("Formato não suportado: envie um arquivo .xlsx ou .csv.")


def _mapear_colunas(df):
    """Renomeia cabeçalhos conhecidos para o schema; devolve (df, faltantes)."""
    renomear = {}
    for coluna in df.columns:
        destino = _ALIASES.get(_normalizar(coluna))
        if destino and destino not in renomear.values():
            renomear[coluna] = destino
    df = df.rename(columns=renomear)
    faltantes = [c for c in COLUNAS if c not in df.columns]
    return df, faltantes


def validar_planilha(df):
    """Valida linha a linha e separa registros bons dos problemáticos.

    Retorna (validos, invalidos):
    - validos: lista de dicts prontos para banco.inserir_registro(s)
    - invalidos: lista de {"linha": nº na planilha, "motivo": texto}
    Levanta ValueError se faltar coluna obrigatória.
    Linhas totalmente vazias são ignoradas.
    """
    df, faltantes = _mapear_colunas(df)
    if faltantes:
        raise ValueError(
            "Faltam colunas obrigatórias na planilha: "
            + ", ".join(faltantes)
            + ". Baixe o modelo e use os mesmos cabeçalhos."
        )
    validos, invalidos = [], []
    for indice, linha in df.iterrows():
        numero_linha = int(indice) + 2  # +1 do cabeçalho, +1 da base 1
        if all(_vazio(linha[c]) for c in COLUNAS):
            continue
        erros = []

        data = _interpretar_data(linha["data"])
        if data is None:
            erros.append(f"data inválida: {linha['data']!r} (use dd/mm/aaaa)")

        area = "" if _vazio(linha["area"]) else str(linha["area"]).strip()
        if not area:
            erros.append("área vazia")

        material = "" if _vazio(linha["material"]) else str(linha["material"]).strip()
        if not material:
            erros.append("material vazio")

        peso = _interpretar_peso(linha["peso_t"])
        if peso is None:
            erros.append(f"peso inválido: {linha['peso_t']!r}")
        elif peso <= 0:
            erros.append("peso deve ser maior que zero")
        elif peso > PESO_MAXIMO_T:
            erros.append(f"peso acima de {PESO_MAXIMO_T} t em uma entrega — confira")

        conforme = _interpretar_conforme(linha["conforme"])
        if conforme is None:
            erros.append(f"conforme inválido: {linha['conforme']!r} (use sim ou não)")

        destino = _interpretar_destino(linha["destino"])
        if destino is None:
            erros.append(
                f"destino inválido: {linha['destino']!r} "
                "(use consumo interno, descarte ou retrabalho)"
            )

        if erros:
            invalidos.append({"linha": numero_linha, "motivo": "; ".join(erros)})
        else:
            validos.append({
                "data": data, "area": area, "material": material,
                "peso_t": peso, "conforme": conforme, "destino": destino,
            })
    return validos, invalidos


def _planilha_base():
    """Workbook do modelo/exportação com cabeçalho formatado."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    livro = Workbook()
    folha = livro.active
    folha.title = "Registros"
    folha.append(COLUNAS)
    for celula in folha[1]:
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor="16324F")
    for coluna, largura in zip("ABCDEF", (12, 14, 22, 10, 11, 18)):
        folha.column_dimensions[coluna].width = largura
    folha.freeze_panes = "A2"
    folha.auto_filter.ref = f"A1:F1"
    return livro, folha


def modelo_planilha_bytes():
    """Modelo .xlsx para baixar: cabeçalhos, exemplos e instruções."""
    from openpyxl.worksheet.datavalidation import DataValidation

    livro, folha = _planilha_base()
    exemplos = [
        [date(2025, 11, 3), "Área 1", "tarugos", 4.5, "sim", "consumo interno"],
        [date(2025, 11, 4), "Área 2", "sucata mista", 3.25, "não", "retrabalho"],
    ]
    for exemplo in exemplos:
        folha.append(exemplo)
    for linha in (2, 3):
        folha.cell(row=linha, column=1).number_format = "DD/MM/YYYY"
        folha.cell(row=linha, column=4).number_format = "#.##0,00"

    validacao_conforme = DataValidation(type="list", formula1='"sim,não"')
    validacao_destino = DataValidation(
        type="list", formula1='"consumo interno,descarte,retrabalho"')
    folha.add_data_validation(validacao_conforme)
    folha.add_data_validation(validacao_destino)
    validacao_conforme.add("E2:E1000")
    validacao_destino.add("F2:F1000")

    instrucoes = livro.create_sheet("Instruções")
    instrucoes.column_dimensions["A"].width = 100
    for texto in [
        "Como preencher (apague as linhas de exemplo ou troque pelos seus dados):",
        "data — dia da entrega, em dd/mm/aaaa (ex.: 03/11/2025).",
        "area — área que entregou o material (ex.: Área 1).",
        "material — tipo de material (ex.: tarugos, sucata mista).",
        "peso_t — peso em toneladas; vírgula decimal vale (ex.: 4,5).",
        "conforme — sim se foi separado corretamente na origem, não caso contrário.",
        "destino — consumo interno, descarte ou retrabalho.",
        "Depois é só enviar o arquivo na aba Importar / Exportar do dashboard.",
        "Atenção: o dashboard público é uma demonstração com dados simulados;",
        "registros importados lá não persistem entre reinicializações do app.",
    ]:
        instrucoes.append([texto])

    saida = io.BytesIO()
    livro.save(saida)
    return saida.getvalue()


def _registros_para_exportar(df):
    """Recorte -> linhas ordenadas por data, só com as colunas do schema."""
    recorte = df.sort_values("data") if len(df) else df
    linhas = []
    for _, linha in recorte.iterrows():
        data = _interpretar_data(linha["data"])
        linhas.append({
            "data": data,
            "area": str(linha["area"]),
            "material": str(linha["material"]),
            "peso_t": float(linha["peso_t"]),
            "conforme": bool(linha["conforme"]),
            "destino": str(linha["destino"]),
        })
    return linhas


def exportar_csv_bytes(df):
    """CSV brasileiro do recorte: ';', vírgula decimal, dd/mm/aaaa.

    O arquivo exportado pode ser reimportado no próprio dashboard.
    """
    linhas = []
    for registro in _registros_para_exportar(df):
        peso = f"{registro['peso_t']:.2f}".replace(".", ",")
        linhas.append(";".join([
            registro["data"].strftime("%d/%m/%Y") if registro["data"] else "",
            registro["area"],
            registro["material"],
            peso,
            "sim" if registro["conforme"] else "não",
            registro["destino"].replace("_", " "),
        ]))
    texto = "\n".join([";".join(COLUNAS)] + linhas) + "\n"
    return texto.encode("utf-8-sig")  # BOM: Excel abre com acento certo


def exportar_excel_bytes(df):
    """Excel do recorte: peso numérico e data de verdade, formato pt-BR."""
    livro, folha = _planilha_base()
    for registro in _registros_para_exportar(df):
        folha.append([
            registro["data"], registro["area"], registro["material"],
            registro["peso_t"], "sim" if registro["conforme"] else "não",
            registro["destino"].replace("_", " "),
        ])
        linha = folha.max_row
        folha.cell(row=linha, column=1).number_format = "DD/MM/YYYY"
        folha.cell(row=linha, column=4).number_format = "#.##0,00"
    saida = io.BytesIO()
    livro.save(saida)
    return saida.getvalue()
