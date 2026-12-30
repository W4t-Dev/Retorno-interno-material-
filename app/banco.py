"""Persistência em SQLite do retorno interno (dados simulados).

O banco é gerado a partir de dados/registros_simulados.csv usando
sql/schema.sql. Como o filesystem do Streamlit Cloud é efêmero, o
dashboard chama garantir_banco() na inicialização: se o .db não existir
(ou estiver vazio), ele é recriado a partir do CSV versionado. Registros
feitos pelo formulário na nuvem valem só até o app reiniciar.
"""
import csv
import sqlite3
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CAMINHO_CSV = RAIZ / "dados" / "registros_simulados.csv"
CAMINHO_SCHEMA = RAIZ / "sql" / "schema.sql"
CAMINHO_BANCO = RAIZ / "dados" / "retorno_interno.db"

DESTINOS = ("consumo_interno", "descarte", "retrabalho")


def _conectar(caminho_banco):
    conexao = sqlite3.connect(caminho_banco)
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao


def _obter_ou_criar(conexao, tabela, nome):
    linha = conexao.execute(
        f"SELECT id FROM {tabela} WHERE nome = ?", (nome,)
    ).fetchone()
    if linha:
        return linha[0]
    return conexao.execute(
        f"INSERT INTO {tabela} (nome) VALUES (?)", (nome,)
    ).lastrowid


def criar_banco(caminho_banco=CAMINHO_BANCO, caminho_csv=CAMINHO_CSV,
                caminho_schema=CAMINHO_SCHEMA):
    """(Re)cria o banco a partir do CSV simulado e devolve o nº de registros."""
    caminho_banco = Path(caminho_banco)
    caminho_banco.parent.mkdir(parents=True, exist_ok=True)
    if caminho_banco.exists():
        caminho_banco.unlink()
    conexao = _conectar(caminho_banco)
    try:
        conexao.executescript(Path(caminho_schema).read_text(encoding="utf-8"))
        with open(caminho_csv, newline="", encoding="utf-8") as arquivo:
            linhas = list(csv.DictReader(arquivo))
        for linha in linhas:
            area_id = _obter_ou_criar(conexao, "areas", linha["area"].strip())
            material_id = _obter_ou_criar(conexao, "materiais", linha["material"].strip())
            conexao.execute(
                "INSERT INTO registros (data, area_id, material_id, peso_t, conforme, destino)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (linha["data"], area_id, material_id, float(linha["peso_t"]),
                 int(linha["conforme"]), linha["destino"]),
            )
        conexao.commit()
        return len(linhas)
    finally:
        conexao.close()


def garantir_banco(caminho_banco=CAMINHO_BANCO, caminho_csv=CAMINHO_CSV,
                   caminho_schema=CAMINHO_SCHEMA):
    """Gera o banco do CSV se ele não existir ou estiver sem registros."""
    caminho_banco = Path(caminho_banco)
    if caminho_banco.exists():
        try:
            conexao = _conectar(caminho_banco)
            try:
                total = conexao.execute("SELECT COUNT(*) FROM registros").fetchone()[0]
            finally:
                conexao.close()
            if total > 0:
                return caminho_banco
        except sqlite3.Error:
            pass  # banco corrompido/incompleto: recria abaixo
    criar_banco(caminho_banco, caminho_csv, caminho_schema)
    return caminho_banco


def carregar_registros(caminho_banco=CAMINHO_BANCO):
    """Registros como DataFrame no mesmo formato do CSV original."""
    import pandas as pd

    conexao = _conectar(caminho_banco)
    try:
        return pd.read_sql_query(
            "SELECT r.data, a.nome AS area, m.nome AS material, r.peso_t,"
            " r.conforme, r.destino"
            " FROM registros r"
            " JOIN areas a ON a.id = r.area_id"
            " JOIN materiais m ON m.id = r.material_id"
            " ORDER BY r.data, r.id",
            conexao,
        )
    finally:
        conexao.close()


def validar_registro(registro):
    """Valida um registro do formulário; devolve lista de erros (vazia = ok)."""
    erros = []
    data = registro.get("data")
    if isinstance(data, str):
        try:
            data = date.fromisoformat(data)
        except ValueError:
            data = None
    if not isinstance(data, date):
        erros.append("Informe uma data válida.")
    if not str(registro.get("area") or "").strip():
        erros.append("Informe a área que entregou o material.")
    if not str(registro.get("material") or "").strip():
        erros.append("Informe o material entregue.")
    try:
        peso = float(registro.get("peso_t"))
        if peso <= 0:
            erros.append("O peso deve ser maior que zero.")
        elif peso > 100:
            erros.append("Peso acima de 100 t em uma entrega — confira o valor.")
    except (TypeError, ValueError):
        erros.append("Informe o peso em toneladas (número).")
    if registro.get("destino") not in DESTINOS:
        erros.append("Escolha um destino válido.")
    return erros


def _gravar(conexao, registro):
    data = registro["data"]
    if isinstance(data, date):
        data = data.isoformat()
    area_id = _obter_ou_criar(conexao, "areas", str(registro["area"]).strip())
    material_id = _obter_ou_criar(conexao, "materiais", str(registro["material"]).strip())
    cursor = conexao.execute(
        "INSERT INTO registros (data, area_id, material_id, peso_t, conforme, destino)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (data, area_id, material_id, float(registro["peso_t"]),
         1 if registro.get("conforme") else 0, registro["destino"]),
    )
    return cursor.lastrowid


def inserir_registro(registro, caminho_banco=CAMINHO_BANCO):
    """Valida e grava um registro; devolve o id. Levanta ValueError se inválido."""
    erros = validar_registro(registro)
    if erros:
        raise ValueError(" ".join(erros))
    conexao = _conectar(caminho_banco)
    try:
        novo_id = _gravar(conexao, registro)
        conexao.commit()
        return novo_id
    finally:
        conexao.close()


def inserir_registros(registros, caminho_banco=CAMINHO_BANCO):
    """Valida e grava vários registros (importação de planilha).

    Tudo ou nada: se algum registro for inválido, levanta ValueError
    sem gravar nenhum. Devolve quantos registros foram gravados.
    """
    for registro in registros:
        erros = validar_registro(registro)
        if erros:
            raise ValueError(" ".join(erros))
    conexao = _conectar(caminho_banco)
    try:
        for registro in registros:
            _gravar(conexao, registro)
        conexao.commit()
        return len(registros)
    finally:
        conexao.close()
