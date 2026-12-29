"""Cria o banco SQLite a partir do CSV simulado.

Uso: python dados/criar_banco.py
Gera dados/retorno_interno.db (não versionado; o dashboard também o
gera automaticamente na primeira execução, inclusive no Streamlit Cloud).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from banco import CAMINHO_BANCO, criar_banco  # noqa: E402

if __name__ == "__main__":
    total = criar_banco()
    print(f"Banco criado em {CAMINHO_BANCO} com {total} registros simulados.")
