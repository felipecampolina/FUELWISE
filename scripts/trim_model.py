"""Reduz o Random Forest publicado para caber em hospedagem com 512 MB de RAM.

Mantém as primeiras N árvores do artefato já treinado (sem retreinar) e registra
a redução nos metadados. As métricas gravadas continuam sendo as do modelo
original de 80 árvores: a redução não foi reavaliada no conjunto de teste.

Uso: python scripts/trim_model.py --trees 40
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fuelwise.config import METADATA_PATH, MODEL_PATH, MODEL_VERSION  # noqa: E402
from fuelwise.data import sha256  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trees", type=int, default=40)
    args = parser.parse_args()

    bundle = joblib.load(MODEL_PATH)
    forest = bundle["model"].named_steps["model"]
    original = len(forest.estimators_)
    if not 0 < args.trees < original:
        raise SystemExit(f"--trees deve estar entre 1 e {original - 1} (artefato atual: {original} árvores).")

    forest.estimators_ = forest.estimators_[: args.trees]
    forest.n_estimators = args.trees

    metadata = bundle["metadata"]
    previous_version = metadata["versao_modelo"]
    metadata["versao_modelo"] = MODEL_VERSION
    metadata["configuracao"]["random_forest"]["n_estimators"] = args.trees
    metadata["reducao_artefato"] = {
        "realizada_em_utc": datetime.now(timezone.utc).isoformat(),
        "versao_origem": previous_version,
        "arvores_originais": original,
        "arvores_mantidas": args.trees,
        "motivo": "Caber no limite de 512 MB de RAM da hospedagem gratuita (Render).",
        "nota": (
            f"Mantidas as primeiras {args.trees} árvores do modelo já ajustado, sem retreino. "
            f"As métricas registradas são do modelo original de {original} árvores e não foram "
            "recalculadas para o modelo reduzido."
        ),
    }

    joblib.dump(bundle, MODEL_PATH, compress=3)
    metadata["artefato_sha256"] = sha256(MODEL_PATH)
    METADATA_PATH.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{previous_version} ({original} árvores) -> {MODEL_VERSION} ({args.trees} árvores)")


if __name__ == "__main__":
    main()
