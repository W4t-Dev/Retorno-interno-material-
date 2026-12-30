"""Testes da importação/exportação de planilha (dados fictícios).

Rode com: python -m unittest discover -s tests
"""
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from banco import carregar_registros, criar_banco, inserir_registros  # noqa: E402
from planilha import (  # noqa: E402
    exportar_csv_bytes,
    exportar_excel_bytes,
    ler_planilha,
    modelo_planilha_bytes,
    validar_planilha,
)


def planilha_exemplo():
    return pd.DataFrame([
        {"data": "03/11/2025", "area": "Área 1", "material": "tarugos",
         "peso_t": "4,5", "conforme": "sim", "destino": "consumo interno"},
        {"data": "2025-11-04", "area": "Área 2", "material": "sucata mista",
         "peso_t": 3.25, "conforme": "não", "destino": "retrabalho"},
        {"data": date(2025, 11, 5), "area": "Área 1", "material": "pregos",
         "peso_t": "1.234,56", "conforme": 1, "destino": "descarte"},
    ])


class TestValidarPlanilha(unittest.TestCase):
    def test_planilha_valida_com_formatos_brasileiros(self):
        validos, invalidos = validar_planilha(planilha_exemplo()[:2])
        self.assertEqual(invalidos, [])
        self.assertEqual(len(validos), 2)
        self.assertEqual(validos[0]["data"], date(2025, 11, 3))
        self.assertEqual(validos[0]["peso_t"], 4.5)  # vírgula decimal
        self.assertTrue(validos[0]["conforme"])
        self.assertEqual(validos[0]["destino"], "consumo_interno")
        self.assertFalse(validos[1]["conforme"])

    def test_virgula_decimal_com_milhar_estoura_limite(self):
        # "1.234,56" é lido como 1234.56 t -> acima do limite de 100 t
        validos, invalidos = validar_planilha(planilha_exemplo()[2:])
        self.assertEqual(validos, [])
        self.assertEqual(len(invalidos), 1)
        self.assertIn("acima de 100", invalidos[0]["motivo"])

    def test_linhas_invalidas_com_motivo_e_numero_da_linha(self):
        df = pd.DataFrame([
            {"data": "32/13/2025", "area": "", "material": "tarugos",
             "peso_t": "abc", "conforme": "talvez", "destino": "lixo"},
            {"data": "03/11/2025", "area": "Área 1", "material": "tarugos",
             "peso_t": -2, "conforme": "sim", "destino": "descarte"},
            {"data": "", "area": "", "material": "",
             "peso_t": "", "conforme": "", "destino": ""},  # vazia: ignora
        ])
        validos, invalidos = validar_planilha(df)
        self.assertEqual(validos, [])
        self.assertEqual([i["linha"] for i in invalidos], [2, 3])
        for trecho in ("data inválida", "área vazia", "peso inválido",
                       "conforme inválido", "destino inválido"):
            self.assertIn(trecho, invalidos[0]["motivo"])
        self.assertIn("maior que zero", invalidos[1]["motivo"])

    def test_coluna_faltando_levanta_erro_claro(self):
        df = planilha_exemplo().drop(columns=["destino"])
        with self.assertRaises(ValueError) as contexto:
            validar_planilha(df)
        self.assertIn("destino", str(contexto.exception))

    def test_cabecalhos_com_acento_e_alias(self):
        df = planilha_exemplo()[:1].rename(columns={
            "area": "Área", "peso_t": "Peso (t)", "conforme": "Conformidade"})
        validos, invalidos = validar_planilha(df)
        self.assertEqual(len(validos), 1)
        self.assertEqual(invalidos, [])


class TestLerPlanilha(unittest.TestCase):
    def test_csv_brasileiro_ponto_e_virgula(self):
        csv = (
            "data;area;material;peso_t;conforme;destino\n"
            "03/11/2025;Área 1;tarugos;4,5;sim;consumo interno\n"
        ).encode("utf-8")
        validos, invalidos = validar_planilha(ler_planilha(csv, "entregas.csv"))
        self.assertEqual(invalidos, [])
        self.assertEqual(validos[0]["peso_t"], 4.5)

    def test_modelo_excel_e_importavel(self):
        validos, invalidos = validar_planilha(
            ler_planilha(modelo_planilha_bytes(), "modelo.xlsx"))
        self.assertEqual(invalidos, [])
        self.assertEqual(len(validos), 2)  # as duas linhas de exemplo

    def test_formato_nao_suportado(self):
        with self.assertRaises(ValueError):
            ler_planilha(b"qualquer coisa", "entregas.txt")


class TestExportacao(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame([
            {"data": "2025-11-03", "area": "Área 1", "material": "tarugos",
             "peso_t": 4.5, "conforme": 1, "destino": "consumo_interno",
             "mes": "2025-11"},
            {"data": "2025-11-04", "area": "Área 2", "material": "pregos",
             "peso_t": 1234.56, "conforme": 0, "destino": "descarte",
             "mes": "2025-11"},
        ])

    def test_csv_brasileiro_e_reimportavel(self):
        conteudo = exportar_csv_bytes(self.df[:1])
        texto = conteudo.decode("utf-8-sig")
        self.assertIn("03/11/2025;Área 1;tarugos;4,50;sim;consumo interno", texto)
        validos, invalidos = validar_planilha(ler_planilha(conteudo, "saida.csv"))
        self.assertEqual(invalidos, [])
        self.assertEqual(validos[0]["peso_t"], 4.5)

    def test_excel_numerico_e_reimportavel(self):
        conteudo = exportar_excel_bytes(self.df[:1])
        validos, invalidos = validar_planilha(ler_planilha(conteudo, "saida.xlsx"))
        self.assertEqual(invalidos, [])
        self.assertEqual(validos[0]["data"], date(2025, 11, 3))
        self.assertEqual(validos[0]["peso_t"], 4.5)

    def test_recorte_vazio_exporta_so_cabecalho(self):
        vazio = self.df.iloc[0:0]
        self.assertEqual(
            exportar_csv_bytes(vazio).decode("utf-8-sig").strip(),
            "data;area;material;peso_t;conforme;destino",
        )
        validos, invalidos = validar_planilha(
            ler_planilha(exportar_excel_bytes(vazio), "vazio.xlsx"))
        self.assertEqual((validos, invalidos), ([], []))


class TestImportacaoNoBanco(unittest.TestCase):
    def test_importar_validos_reflete_nos_registros(self):
        with tempfile.TemporaryDirectory() as tmp:
            banco = Path(tmp) / "teste.db"
            criar_banco(banco)
            validos, _ = validar_planilha(planilha_exemplo()[:2])
            self.assertEqual(inserir_registros(validos, caminho_banco=banco), 2)
            df = carregar_registros(banco)
            self.assertEqual(len(df), 284)
            self.assertEqual(df.iloc[-1]["destino"], "retrabalho")

    def test_lote_com_invalido_nao_grava_nada(self):
        with tempfile.TemporaryDirectory() as tmp:
            banco = Path(tmp) / "teste.db"
            criar_banco(banco)
            lote = [
                {"data": date(2025, 11, 3), "area": "Área 1",
                 "material": "tarugos", "peso_t": 4.5, "conforme": True,
                 "destino": "consumo_interno"},
                {"data": date(2025, 11, 4), "area": "Área 1",
                 "material": "tarugos", "peso_t": 0, "conforme": True,
                 "destino": "consumo_interno"},
            ]
            with self.assertRaises(ValueError):
                inserir_registros(lote, caminho_banco=banco)
            self.assertEqual(len(carregar_registros(banco)), 282)


if __name__ == "__main__":
    unittest.main()
