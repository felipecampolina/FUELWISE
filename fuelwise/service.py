from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import joblib
import pandas as pd

from fuelwise.config import (
    CLASSIFICATION_TOLERANCE,
    LOW_COVERAGE_THRESHOLD,
    MODEL_PATH,
)
from fuelwise.data import ascii_key, normalize_text
from fuelwise.modeling import FEATURES


class InputError(ValueError):
    pass


@dataclass
class PredictionService:
    bundle: dict[str, Any]

    @classmethod
    def load(cls) -> "PredictionService":
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                "Artefato do modelo ausente. Execute: python scripts/train.py"
            )
        return cls(joblib.load(MODEL_PATH))

    @property
    def metadata(self) -> dict[str, Any]:
        return self.bundle["metadata"]

    @property
    def options(self) -> dict[str, Any]:
        return self.bundle["options"]

    def _validate(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise InputError("A requisição deve conter um objeto JSON.")
        uf = normalize_text(payload.get("uf"))
        municipio = normalize_text(payload.get("municipio"))
        combustivel = normalize_text(payload.get("combustivel"))
        bandeira = normalize_text(payload.get("bandeira"))
        if not uf or not municipio or not combustivel:
            raise InputError("UF, município e combustível são obrigatórios.")
        try:
            fuels = self.options[uf][municipio]
        except KeyError as exc:
            raise InputError("A combinação de UF e município não é suportada.") from exc
        if combustivel not in fuels:
            raise InputError("O combustível não está disponível para essa localidade.")
        allowed_brands = fuels[combustivel]
        if bandeira and bandeira not in allowed_brands:
            raise InputError("A bandeira não está disponível para essa combinação.")
        selected_brand = bandeira or self.bundle["fallback_brands"].get(
            ascii_key(uf, municipio, combustivel), "SEM BANDEIRA INFORMADA"
        )
        observed = payload.get("preco_observado")
        if observed in (None, ""):
            observed_price = None
        else:
            try:
                observed_price = float(str(observed).replace(",", "."))
            except (TypeError, ValueError) as exc:
                raise InputError("O preço observado deve ser um número positivo.") from exc
            if not math.isfinite(observed_price) or observed_price <= 0 or observed_price > 20:
                raise InputError("O preço observado deve estar entre R$ 0,01 e R$ 20,00 por litro.")
        return {
            "uf": uf,
            "municipio": municipio,
            "combustivel": combustivel,
            "bandeira": selected_brand,
            "bandeira_informada": bandeira or None,
            "preco_observado": observed_price,
        }

    def predict(self, payload: dict[str, Any]) -> dict[str, Any]:
        values = self._validate(payload)
        reference = pd.Timestamp(self.metadata["periodo_dados"]["fim"])
        row = pd.DataFrame(
            [
                {
                    **values,
                    "ano": reference.year,
                    "mes": reference.month,
                    "dia_ordinal": (reference - pd.Timestamp("2024-01-01")).days,
                }
            ]
        )
        estimate = float(self.bundle["model"].predict(row[FEATURES])[0])
        if not math.isfinite(estimate) or estimate <= 0:
            raise RuntimeError("O modelo produziu uma estimativa inválida.")
        stats_key = ascii_key(
            values["uf"],
            values["municipio"],
            values["combustivel"],
            values["bandeira_informada"] or "*",
        )
        stats = self.bundle["recent_stats"].get(stats_key)
        count = int(stats["observacoes"]) if stats else 0
        result: dict[str, Any] = {
            "estimativa": round(estimate, 3),
            "unidade": "R$/L",
            "versao_modelo": self.metadata["versao_modelo"],
            "referencia_dados": self.metadata["periodo_dados"]["fim"],
            "baixa_representatividade": count < LOW_COVERAGE_THRESHOLD,
            "limiar_baixa_representatividade": LOW_COVERAGE_THRESHOLD,
            "observacoes_recentes": count,
            "estatisticas_recentes": stats,
            "aviso": (
                "Estimativa de IA baseada em dados históricos da ANP; não é preço oficial "
                "nem garantia de preço atual ou futuro."
            ),
        }
        observed = values["preco_observado"]
        if observed is not None:
            difference = observed - estimate
            lower = estimate * (1 - CLASSIFICATION_TOLERANCE)
            upper = estimate * (1 + CLASSIFICATION_TOLERANCE)
            if observed < lower:
                classification = "abaixo do esperado"
            elif observed > upper:
                classification = "acima do esperado"
            else:
                classification = "dentro do esperado"
            result["comparacao"] = {
                "preco_observado": round(observed, 3),
                "diferenca": round(difference, 3),
                "classificacao": classification,
                "tolerancia_percentual": CLASSIFICATION_TOLERANCE * 100,
            }
        return result

