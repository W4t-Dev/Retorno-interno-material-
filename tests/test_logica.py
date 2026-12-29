"""Testes da lógica do dashboard (dados fictícios montados no próprio teste).

Rode com: python -m unittest discover -s tests
"""
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from logica import (  # noqa: E402
    conformidade_mensal,
    filtrar,
    metricas,
    preparar,
)


def dados_exemplo():
    return preparar(pd.DataFrame([
        {"data": "2025-01-05", "area": "Área 1", "material": "tarugos",
         "peso_t": 10.0, "conforme": 1, "destino": "consumo_interno"},
        {"data": "2025-01-20", "area": "Área 2", "material": "pregos",
         "peso_t": 4.0, "conforme": 0, "destino": "retrabalho"},
        {"data": "2025-02-03", "area": "Área 1", "material": "tarugos",
         "peso_t": 6.0, "conforme": 1, "destino": "consumo_interno"},
        {"data": "2025-02-15", "area": "Área 1", "material": "peças curtas",
         "peso_t": 2.0, "conforme": 0, "destino": "descarte"},
    ]))


class TestFiltrar(unittest.TestCase):
    def setUp(self):
        self.df = dados_exemplo()

    def test_sem_filtro_retorna_tudo(self):
        self.assertEqual(len(filtrar(self.df)), 4)

    def test_filtro_por_area(self):
        recorte = filtrar(self.df, areas=["Área 1"])
        self.assertEqual(len(recorte), 3)
        self.assertTrue((recorte["area"] == "Área 1").all())

    def test_filtro_por_mes(self):
        recorte = filtrar(self.df, meses=["2025-02"])
        self.assertEqual(len(recorte), 2)

    def test_filtro_combinado_area_mes_destino(self):
        recorte = filtrar(self.df, areas=["Área 1"], meses=["2025-01"],
                          destinos=["consumo_interno"])
        self.assertEqual(len(recorte), 1)
        self.assertEqual(recorte.iloc[0]["peso_t"], 10.0)

    def test_nada_selecionado_recorte_vazio(self):
        self.assertTrue(filtrar(self.df, areas=[]).empty)


class TestMetricas(unittest.TestCase):
    def setUp(self):
        self.df = dados_exemplo()

    def test_metricas_gerais(self):
        m = metricas(self.df, preco_t=450, meta_t=1800)
        self.assertEqual(m["registros"], 4)
        self.assertEqual(m["volume_reaproveitado_t"], 16.0)  # só consumo_interno
        self.assertEqual(m["economia_estimada_rs"], 16.0 * 450)
        self.assertEqual(m["conformidade_pct"], 50.0)
        self.assertAlmostEqual(m["meta_pct"], 100 * 16.0 / 1800)

    def test_metricas_do_recorte_filtrado(self):
        m = metricas(filtrar(self.df, areas=["Área 2"]))
        self.assertEqual(m["volume_reaproveitado_t"], 0.0)  # foi para retrabalho
        self.assertEqual(m["conformidade_pct"], 0.0)

    def test_recorte_vazio_nao_quebra(self):
        m = metricas(filtrar(self.df, areas=[]))
        self.assertEqual(m, {"registros": 0, "volume_reaproveitado_t": 0.0,
                             "economia_estimada_rs": 0.0, "conformidade_pct": 0.0,
                             "meta_pct": 0.0})


class TestConformidadeMensal(unittest.TestCase):
    def setUp(self):
        self.df = dados_exemplo()

    def test_percentual_por_mes(self):
        serie = conformidade_mensal(self.df)
        self.assertEqual(list(serie.index), ["2025-01", "2025-02"])
        self.assertEqual(serie["2025-01"], 50.0)
        self.assertEqual(serie["2025-02"], 50.0)

    def test_respeita_filtro_de_area(self):
        serie = conformidade_mensal(filtrar(self.df, areas=["Área 1"]))
        self.assertEqual(serie["2025-01"], 100.0)
        self.assertEqual(serie["2025-02"], 50.0)

    def test_recorte_vazio_serie_vazia(self):
        self.assertTrue(conformidade_mensal(filtrar(self.df, meses=[])).empty)


if __name__ == "__main__":
    unittest.main()
