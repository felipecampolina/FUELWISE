"""Validate ANP data, train candidates and publish one local model artifact."""

from __future__ import annotations

import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
import sklearn


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fuelwise.config import (  # noqa: E402
    ARTIFACT_DIR,
    CLASSIFICATION_TOLERANCE,
    LOW_COVERAGE_THRESHOLD,
    METADATA_PATH,
    MODEL_PATH,
    MODEL_VERSION,
    RANDOM_SEED,
    RECENT_WINDOW_DAYS,
)
from fuelwise.data import aggregate_for_training, ascii_key, load_and_clean, sha256  # noqa: E402
from fuelwise.modeling import FEATURES, train_and_compare  # noqa: E402


def build_options(data: pd.DataFrame) -> dict:
    options: dict = {}
    rows = data[["uf", "municipio", "combustivel", "bandeira"]].drop_duplicates()
    for row in rows.itertuples(index=False):
        brands = options.setdefault(row.uf, {}).setdefault(row.municipio, {}).setdefault(
            row.combustivel, []
        )
        brands.append(row.bandeira)
    for cities in options.values():
        for fuels in cities.values():
            for fuel, brands in fuels.items():
                fuels[fuel] = sorted(set(brands))
    return options


def build_recent_context(data: pd.DataFrame) -> tuple[dict, dict]:
    latest = data["data_coleta"].max()
    recent = data[data["data_coleta"] > latest - pd.Timedelta(days=RECENT_WINDOW_DAYS)]
    recent_stats: dict = {}
    fallback_brands: dict = {}
    base = ["uf", "municipio", "combustivel"]
    for keys, group in recent.groupby(base, observed=True):
        generic_key = ascii_key(*keys, "*")
        recent_stats[generic_key] = {
            "media": round(float(group["preco"].mean()), 3),
            "minimo": round(float(group["preco"].min()), 3),
            "maximo": round(float(group["preco"].max()), 3),
            "observacoes": int(len(group)),
            "periodo_inicio": group["data_coleta"].min().strftime("%Y-%m-%d"),
            "periodo_fim": group["data_coleta"].max().strftime("%Y-%m-%d"),
        }
        fallback_brands[ascii_key(*keys)] = group["bandeira"].mode().iloc[0]
    for keys, group in recent.groupby(base + ["bandeira"], observed=True):
        recent_stats[ascii_key(*keys)] = {
            "media": round(float(group["preco"].mean()), 3),
            "minimo": round(float(group["preco"].min()), 3),
            "maximo": round(float(group["preco"].max()), 3),
            "observacoes": int(len(group)),
            "periodo_inicio": group["data_coleta"].min().strftime("%Y-%m-%d"),
            "periodo_fim": group["data_coleta"].max().strftime("%Y-%m-%d"),
        }
    return recent_stats, fallback_brands


def main() -> None:
    print("1/5 Validando e preparando dados oficiais da ANP...")
    raw, quality = load_and_clean()
    dataset = aggregate_for_training(raw)
    validation_start = pd.Timestamp("2026-07-01")
    test_start = pd.Timestamp("2026-10-01")
    selection_train = dataset[dataset["data_coleta"] < validation_start].copy()
    validation = dataset[
        (dataset["data_coleta"] >= validation_start)
        & (dataset["data_coleta"] < test_start)
    ].copy()
    train = dataset[dataset["data_coleta"] < test_start].copy()
    test = dataset[dataset["data_coleta"] >= test_start].copy()
    if selection_train.empty or validation.empty or train.empty or test.empty:
        raise RuntimeError("A divisão temporal produziu conjunto vazio.")
    if train["data_coleta"].max() >= test["data_coleta"].min():
        raise RuntimeError("A divisão temporal apresenta sobreposição.")

    print(
        f"2/5 Seleção: {len(selection_train):,} treino + {len(validation):,} validação; "
        f"treino final: {len(train):,}; teste: {len(test):,} grupos"
    )
    model, comparison = train_and_compare(selection_train, validation, train, test)
    reevaluation_files = list(ARTIFACT_DIR.glob("reevaluation_*.json"))
    reevaluation_path = max(reevaluation_files, key=lambda path: path.stat().st_mtime) if reevaluation_files else None
    prior_reevaluation = (
        json.loads(reevaluation_path.read_text(encoding="utf-8"))
        if reevaluation_path
        else None
    )
    print("2b/5 Reajustando o modelo aprovado com todos os dados disponíveis...")
    model.fit(dataset[FEATURES], dataset["preco"])
    print("3/5 Construindo opções e estatísticas recentes...")
    recent_stats, fallback_brands = build_recent_context(raw)
    metadata = {
        "versao_modelo": MODEL_VERSION,
        "versao_codigo": "workspace inicial sem commit Git",
        "treinado_em_utc": datetime.now(timezone.utc).isoformat(),
        "algoritmo_selecionado": comparison["selecionado"],
        "metricas_validacao": comparison["validacao"],
        "metricas_teste": comparison["teste"],
        "metrica_selecao": "MAE",
        "reavaliacao_versao_anterior": prior_reevaluation,
        "seed": RANDOM_SEED,
        "periodo_dados": {
            "inicio": raw["data_coleta"].min().strftime("%Y-%m-%d"),
            "fim": raw["data_coleta"].max().strftime("%Y-%m-%d"),
        },
        "divisao_temporal": {
            "selecao_treino_inicio": selection_train["data_coleta"].min().strftime("%Y-%m-%d"),
            "selecao_treino_fim": selection_train["data_coleta"].max().strftime("%Y-%m-%d"),
            "validacao_inicio": validation["data_coleta"].min().strftime("%Y-%m-%d"),
            "validacao_fim": validation["data_coleta"].max().strftime("%Y-%m-%d"),
            "treino_inicio": train["data_coleta"].min().strftime("%Y-%m-%d"),
            "treino_fim": train["data_coleta"].max().strftime("%Y-%m-%d"),
            "teste_inicio": test["data_coleta"].min().strftime("%Y-%m-%d"),
            "teste_fim": test["data_coleta"].max().strftime("%Y-%m-%d"),
            "linhas_agregadas_treino": int(len(train)),
            "linhas_agregadas_validacao": int(len(validation)),
            "linhas_agregadas_teste": int(len(test)),
            "regra": (
                "modelos selecionados em validação 2026-07-01 a 2026-09-30; "
                "avaliados em teste final 2026-10-01 a 2026-11-27"
            ),
        },
        "ajuste_artefato_publicado": {
            "inicio": dataset["data_coleta"].min().strftime("%Y-%m-%d"),
            "fim": dataset["data_coleta"].max().strftime("%Y-%m-%d"),
            "linhas_agregadas": int(len(dataset)),
            "nota": (
                "Após congelar algoritmo/configuração e registrar o teste final, "
                "o modelo aprovado foi reajustado com todos os dados disponíveis."
            ),
        },
        "configuracao": {
            "tolerancia_classificacao": CLASSIFICATION_TOLERANCE,
            "limiar_baixa_representatividade": LOW_COVERAGE_THRESHOLD,
            "janela_estatisticas_dias": RECENT_WINDOW_DAYS,
            "random_forest": {
                "n_estimators": 80,
                "max_depth": 18,
                "min_samples_leaf": 5,
                "max_features": 0.8,
            },
        },
        "ambiente": {
            "python": platform.python_version(),
            "scikit_learn": sklearn.__version__,
            "plataforma": platform.platform(),
        },
        "qualidade_dados": quality,
        "limitacoes": [
            "Existe lacuna de dados entre janeiro e junho de 2025.",
            "A bandeira omitida usa a bandeira mais frequente do recorte recente como entrada do modelo.",
            "Categorias e eventos posteriores a 27/11/2026 não foram avaliados.",
            "As métricas globais não garantem a mesma qualidade em toda combinação local.",
            "Novembro de 2026 usa o recorte oficial das quatro últimas semanas, não um mês consolidado.",
        ],
    }
    bundle = {
        "model": model,
        "metadata": metadata,
        "options": build_options(raw),
        "recent_stats": recent_stats,
        "fallback_brands": fallback_brands,
    }
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    print("4/5 Salvando artefato e metadados...")
    joblib.dump(bundle, MODEL_PATH, compress=3)
    metadata["artefato_sha256"] = sha256(MODEL_PATH)
    METADATA_PATH.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("5/5 Concluído")
    print(json.dumps(comparison, ensure_ascii=False, indent=2))
    print(f"Artefato: {MODEL_PATH}")


if __name__ == "__main__":
    main()

