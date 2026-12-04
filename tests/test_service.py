from __future__ import annotations

import json
import unittest

import numpy as np

from fuelwise.config import METADATA_PATH
from fuelwise.data import ascii_key
from fuelwise.service import InputError, PredictionService


class ConstantModel:
    def predict(self, rows):
        return np.full(len(rows), 10.0)


def service_fixture() -> PredictionService:
    stats_key = ascii_key("MG", "BELO HORIZONTE", "GASOLINA", "*")
    return PredictionService(
        {
            "model": ConstantModel(),
            "metadata": {
                "versao_modelo": "test-1",
                "periodo_dados": {"fim": "2026-06-30"},
            },
            "options": {
                "MG": {"BELO HORIZONTE": {"GASOLINA": ["BRANCA", "IPIRANGA"]}}
            },
            "fallback_brands": {
                ascii_key("MG", "BELO HORIZONTE", "GASOLINA"): "BRANCA"
            },
            "recent_stats": {
                stats_key: {
                    "media": 6.2,
                    "minimo": 5.9,
                    "maximo": 6.5,
                    "observacoes": 30,
                }
            },
        }
    )


class PredictionServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = service_fixture()
        self.base = {
            "uf": "MG",
            "municipio": "Belo Horizonte",
            "combustivel": "Gasolina",
            "bandeira": "",
        }

    def test_query_without_optional_fields(self):
        result = self.service.predict(self.base)
        self.assertEqual(result["estimativa"], 10.0)
        self.assertNotIn("comparacao", result)
        self.assertFalse(result["baixa_representatividade"])

    def test_classification_boundaries_are_inclusive(self):
        expectations = [
            (9.49, "abaixo do esperado"),
            (9.50, "dentro do esperado"),
            (10.50, "dentro do esperado"),
            (10.51, "acima do esperado"),
        ]
        for price, expected in expectations:
            with self.subTest(price=price):
                result = self.service.predict({**self.base, "preco_observado": price})
                self.assertEqual(result["comparacao"]["classificacao"], expected)

    def test_rejects_invalid_location_and_price(self):
        with self.assertRaises(InputError):
            self.service.predict({**self.base, "municipio": "CONTAGEM"})
        for price in ("texto", 0, -1, "NaN", 21):
            with self.subTest(price=price), self.assertRaises(InputError):
                self.service.predict({**self.base, "preco_observado": price})

    def test_rejects_unknown_brand(self):
        with self.assertRaises(InputError):
            self.service.predict({**self.base, "bandeira": "DESCONHECIDA"})


class PublishedArtifactTests(unittest.TestCase):
    def test_published_artifact_loads_and_predicts(self):
        service = PredictionService.load()
        uf = sorted(service.options)[0]
        city = sorted(service.options[uf])[0]
        fuel = sorted(service.options[uf][city])[0]
        result = service.predict({"uf": uf, "municipio": city, "combustivel": fuel})
        self.assertGreater(result["estimativa"], 0)
        self.assertIn("Estimativa de IA", result["aviso"])

    def test_temporal_split_has_no_overlap(self):
        metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
        split = metadata["divisao_temporal"]
        self.assertLess(split["selecao_treino_fim"], split["validacao_inicio"])
        self.assertLess(split["validacao_fim"], split["teste_inicio"])
        self.assertLess(split["treino_fim"], split["teste_inicio"])
        self.assertEqual(metadata["seed"], 42)
        self.assertIn("regressao_linear_baseline", metadata["metricas_teste"])
        self.assertEqual(metadata["versao_modelo"], "fuelwise-1.1.1")
        self.assertEqual(metadata["periodo_dados"]["fim"], "2026-11-27")
        self.assertEqual(metadata["ajuste_artefato_publicado"]["fim"], "2026-11-27")
        self.assertTrue(metadata["reavaliacao_versao_anterior"]["revisao_recomendada"])


if __name__ == "__main__":
    unittest.main()

