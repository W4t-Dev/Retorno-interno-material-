"""Testes da persistência SQLite e da validação do formulário.

Rode com: python -m unittest discover -s tests
"""
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from banco import (  # noqa: E402
    carregar_registros,
    criar_banco,
    garantir_banco,
    inserir_registro,
    validar_registro,
)

RAIZ = Path(__file__).resolve().parent.parent


class TestBanco(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.banco = Path(self.tmp.name) / "teste.db"

    def tearDown(self):
        self.tmp.cleanup()

    def test_criar_banco_a_partir_do_csv(self):
        total = criar_banco(self.banco)
        self.assertEqual(total, 282)
        df = carregar_registros(self.banco)
        self.assertEqual(len(df), 282)
        self.assertEqual(
            list(df.columns),
            ["data", "area", "material", "peso_t", "conforme", "destino"],
        )
        self.assertTrue((df["peso_t"] > 0).all())

    def test_garantir_banco_gera_quando_nao_existe_e_reaproveita(self):
        garantir_banco(self.banco)
        self.assertTrue(self.banco.exists())
        inserir_registro(
            {"data": date(2025, 11, 3), "area": "Área 1", "material": "tarugos",
             "peso_t": 5.0, "conforme": True, "destino": "consumo_interno"},
            caminho_banco=self.banco,
        )
        garantir_banco(self.banco)  # não pode apagar o registro novo
        self.assertEqual(len(carregar_registros(self.banco)), 283)

    def test_inserir_registro_do_formulario(self):
        criar_banco(self.banco)
        novo_id = inserir_registro(
            {"data": "2025-11-04", "area": "Área Nova", "material": "sucata mista",
             "peso_t": 3.25, "conforme": False, "destino": "retrabalho"},
            caminho_banco=self.banco,
        )
        self.assertIsInstance(novo_id, int)
        df = carregar_registros(self.banco)
        ultimo = df.iloc[-1]
        self.assertEqual(ultimo["area"], "Área Nova")  # área criada na hora
        self.assertEqual(ultimo["conforme"], 0)
        self.assertEqual(ultimo["destino"], "retrabalho")

    def test_inserir_invalido_levanta_e_nao_grava(self):
        criar_banco(self.banco)
        with self.assertRaises(ValueError):
            inserir_registro(
                {"data": date(2025, 11, 4), "area": "Área 1", "material": "tarugos",
                 "peso_t": 0, "conforme": True, "destino": "consumo_interno"},
                caminho_banco=self.banco,
            )
        self.assertEqual(len(carregar_registros(self.banco)), 282)


class TestValidacao(unittest.TestCase):
    def registro_ok(self):
        return {"data": date(2025, 11, 3), "area": "Área 1", "material": "tarugos",
                "peso_t": 4.5, "conforme": True, "destino": "consumo_interno"}

    def test_registro_valido_sem_erros(self):
        self.assertEqual(validar_registro(self.registro_ok()), [])

    def test_peso_zero_ou_negativo(self):
        for peso in (0, -1, "abc", None):
            registro = self.registro_ok()
            registro["peso_t"] = peso
            self.assertTrue(validar_registro(registro), f"peso={peso}")

    def test_campos_vazios_e_destino_invalido(self):
        registro = self.registro_ok()
        registro.update({"area": "  ", "material": "", "destino": "lixo",
                         "data": "não é data"})
        self.assertEqual(len(validar_registro(registro)), 4)


if __name__ == "__main__":
    unittest.main()
