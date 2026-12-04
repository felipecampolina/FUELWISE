from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

from fuelwise.config import RANDOM_SEED


CATEGORICAL = ["uf", "municipio", "combustivel", "bandeira"]
NUMERIC = ["ano", "mes", "dia_ordinal"]
FEATURES = CATEGORICAL + NUMERIC


def make_baseline() -> Pipeline:
    categorical = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", min_frequency=2)),
        ]
    )
    numeric = Pipeline(
        [("imputer", SimpleImputer(strategy="median")), ("scale", StandardScaler())]
    )
    return Pipeline(
        [
            (
                "preprocess",
                ColumnTransformer(
                    [("categorical", categorical, CATEGORICAL), ("numeric", numeric, NUMERIC)]
                ),
            ),
            ("model", LinearRegression()),
        ]
    )


def make_candidate() -> Pipeline:
    categorical = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            (
                "encoder",
                OrdinalEncoder(
                    handle_unknown="use_encoded_value", unknown_value=-1,
                    encoded_missing_value=-1,
                ),
            ),
        ]
    )
    preprocess = ColumnTransformer(
        [
            ("categorical", categorical, CATEGORICAL),
            ("numeric", SimpleImputer(strategy="median"), NUMERIC),
        ]
    )
    return Pipeline(
        [
            ("preprocess", preprocess),
            (
                "model",
                RandomForestRegressor(
                    n_estimators=40,  # 40 árvores: cabe nos 512 MB de RAM do Render (plano gratuito)
                    max_depth=18,
                    min_samples_leaf=5,
                    max_features=0.8,
                    n_jobs=-1,
                    random_state=RANDOM_SEED,
                ),
            ),
        ]
    )


def metrics(y_true: pd.Series, predictions: np.ndarray) -> dict[str, float]:
    if not np.isfinite(predictions).all():
        raise RuntimeError("O modelo produziu predições não finitas na avaliação.")
    return {
        "mae": float(mean_absolute_error(y_true, predictions)),
        "rmse": float(math.sqrt(mean_squared_error(y_true, predictions))),
        "r2": float(r2_score(y_true, predictions)),
        "predicao_minima": float(np.min(predictions)),
        "predicao_maxima": float(np.max(predictions)),
    }


def _new_models() -> dict[str, Pipeline]:
    return {
        "regressao_linear_baseline": make_baseline(),
        "random_forest_candidato": make_candidate(),
    }


def train_and_compare(
    selection_train: pd.DataFrame,
    validation: pd.DataFrame,
    final_train: pd.DataFrame,
    test: pd.DataFrame,
) -> tuple[Pipeline, dict[str, Any]]:
    validation_results: dict[str, dict[str, float]] = {}
    for name, model in _new_models().items():
        model.fit(selection_train[FEATURES], selection_train["preco"])
        validation_results[name] = metrics(
            validation["preco"], model.predict(validation[FEATURES])
        )
    selected_name = min(validation_results, key=lambda name: validation_results[name]["mae"])

    final_models = _new_models()
    test_results: dict[str, dict[str, float]] = {}
    for name, model in final_models.items():
        model.fit(final_train[FEATURES], final_train["preco"])
        test_results[name] = metrics(test["preco"], model.predict(test[FEATURES]))
    selected_test = test_results[selected_name]
    if selected_test["predicao_minima"] <= 0 or selected_test["predicao_maxima"] > 20:
        raise RuntimeError("O candidato selecionado produziu preço implausível no teste.")
    return final_models[selected_name], {
        "validacao": validation_results,
        "teste": test_results,
        "selecionado": selected_name,
        "criterio_selecao": "menor MAE na validação temporal",
    }

