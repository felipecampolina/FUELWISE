"""Evaluate the currently published model on newer, untouched ANP data."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fuelwise.config import ARTIFACT_DIR, CURRENT_2026_DATASETS  # noqa: E402
from fuelwise.data import aggregate_for_training, load_and_clean  # noqa: E402
from fuelwise.modeling import FEATURES, metrics  # noqa: E402
from fuelwise.service import PredictionService  # noqa: E402


REVIEW_THRESHOLD = 0.20


def main() -> None:
    service = PredictionService.load()
    current, quality = load_and_clean(CURRENT_2026_DATASETS, write_report=False)
    published_end = pd.Timestamp(service.metadata["periodo_dados"]["fim"])
    current = current[current["data_coleta"] > published_end].copy()
    if current.empty:
        raise RuntimeError(
            "Não há observações posteriores ao fim dos dados do modelo ativo "
            f"({published_end:%Y-%m-%d}). Configure um novo lote oficial antes de reavaliar."
        )
    evaluation = aggregate_for_training(current)
    predictions = service.bundle["model"].predict(evaluation[FEATURES])
    observed = metrics(evaluation["preco"], predictions)
    original = service.metadata["metricas_teste"][service.metadata["algoritmo_selecionado"]]
    mae_change = observed["mae"] / original["mae"] - 1
    result = {
        "avaliado_em_utc": datetime.now(timezone.utc).isoformat(),
        "versao_avaliada": service.metadata["versao_modelo"],
        "periodo_novo": {
            "inicio": current["data_coleta"].min().strftime("%Y-%m-%d"),
            "fim": current["data_coleta"].max().strftime("%Y-%m-%d"),
        },
        "linhas_novas": int(len(current)),
        "grupos_avaliados": int(len(evaluation)),
        "metricas_originais": original,
        "metricas_periodo_novo": observed,
        "variacao_relativa_mae": float(mae_change),
        "limiar_revisao_relativa_mae": REVIEW_THRESHOLD,
        "revisao_recomendada": bool(mae_change > REVIEW_THRESHOLD),
        "qualidade_lote_novo": quality,
        "nota": (
            "A reavaliação não altera o modelo. O limiar de 20% é uma decisão "
            "versionada deste MVP para acionar revisão humana, não aprovação automática."
        ),
    }
    output = ARTIFACT_DIR / (
        f"reevaluation_{current['data_coleta'].min():%Y-%m-%d}_"
        f"{current['data_coleta'].max():%Y-%m-%d}.json"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
