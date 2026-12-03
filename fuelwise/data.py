from __future__ import annotations

import hashlib
import json
import unicodedata
from pathlib import Path

import pandas as pd

from fuelwise.config import DATASETS, EXPECTED_COLUMNS, QUALITY_PATH, RAW_DIR


COLUMN_MAP = {
    "Estado - Sigla": "uf",
    "Municipio": "municipio",
    "CNPJ da Revenda": "estabelecimento_id",
    "Produto": "combustivel",
    "Data da Coleta": "data_coleta",
    "Valor de Venda": "preco",
    "Bandeira": "bandeira",
}


class DataValidationError(ValueError):
    """Raised when an ANP batch cannot be safely used."""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize_text(value: object) -> str:
    text = "" if pd.isna(value) else str(value).strip().upper()
    return " ".join(text.split())


def _read_batch(spec: dict[str, str]) -> tuple[pd.DataFrame, dict]:
    path = RAW_DIR / spec["filename"]
    if not path.exists():
        raise FileNotFoundError(
            f"Lote ausente: {path}. Execute: python scripts/download_data.py"
        )
    header = pd.read_csv(path, sep=";", encoding="utf-8-sig", nrows=0)
    missing = EXPECTED_COLUMNS.difference(header.columns)
    if missing:
        raise DataValidationError(
            f"{path.name}: colunas obrigatórias ausentes: {sorted(missing)}"
        )
    frame = pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
        usecols=list(COLUMN_MAP),
        dtype=str,
        low_memory=False,
    ).rename(columns=COLUMN_MAP)
    frame["data_coleta"] = pd.to_datetime(
        frame["data_coleta"], dayfirst=True, errors="coerce"
    )
    observed_start = frame["data_coleta"].min()
    observed_end = frame["data_coleta"].max()
    expected_start = pd.Timestamp(spec["expected_start"])
    expected_end = pd.Timestamp(spec["expected_end"])
    if observed_start != expected_start or observed_end != expected_end:
        raise DataValidationError(
            f"{path.name}: período observado {observed_start:%Y-%m-%d} a "
            f"{observed_end:%Y-%m-%d}; esperado {expected_start:%Y-%m-%d} a "
            f"{expected_end:%Y-%m-%d}. Lote rejeitado."
        )
    return frame, {
        "arquivo": path.name,
        "url": spec["url"],
        "sha256": sha256(path),
        "linhas_lidas": int(len(frame)),
        "periodo_inicio": observed_start.strftime("%Y-%m-%d"),
        "periodo_fim": observed_end.strftime("%Y-%m-%d"),
    }


def load_and_clean(
    datasets: list[dict[str, str]] | None = None, *, write_report: bool = True
) -> tuple[pd.DataFrame, dict]:
    frames: list[pd.DataFrame] = []
    batches: list[dict] = []
    for spec in datasets or DATASETS:
        frame, report = _read_batch(spec)
        frames.append(frame)
        batches.append(report)

    data = pd.concat(frames, ignore_index=True)
    total = len(data)
    missing_before = data[list(COLUMN_MAP.values())].isna().sum().astype(int).to_dict()
    for column in ("uf", "municipio", "combustivel", "bandeira"):
        data[column] = data[column].map(normalize_text)
    data["bandeira"] = data["bandeira"].replace("", "SEM BANDEIRA INFORMADA")
    data["preco"] = pd.to_numeric(
        data["preco"].str.replace(",", ".", regex=False), errors="coerce"
    )
    required = ["uf", "municipio", "combustivel", "data_coleta", "preco"]
    invalid_required = data[required].isna().any(axis=1) | (
        data[["uf", "municipio", "combustivel"]] == ""
    ).any(axis=1)
    invalid_price = data["preco"].isna() | (data["preco"] <= 0) | (data["preco"] > 20)
    duplicate_key = [
        "estabelecimento_id",
        "uf",
        "municipio",
        "combustivel",
        "data_coleta",
        "preco",
        "bandeira",
    ]
    duplicates = data.duplicated(subset=duplicate_key).sum()
    data = (
        data.loc[~invalid_required & ~invalid_price]
        .drop_duplicates(subset=duplicate_key)
        .copy()
    )
    data["ano"] = data["data_coleta"].dt.year.astype(int)
    data["mes"] = data["data_coleta"].dt.month.astype(int)
    data["dia_ordinal"] = (
        data["data_coleta"] - pd.Timestamp("2024-01-01")
    ).dt.days.astype(int)
    report = {
        "fonte": "Agência Nacional do Petróleo, Gás Natural e Biocombustíveis (ANP)",
        "formato": "CSV UTF-8, delimitado por ponto e vírgula; lotes históricos em ZIP",
        "lotes": batches,
        "linhas_lidas": int(total),
        "ausentes_antes_tratamento": missing_before,
        "linhas_com_campo_obrigatorio_invalido": int(invalid_required.sum()),
        "linhas_com_preco_invalido": int(invalid_price.sum()),
        "duplicatas_exatas_removidas": int(duplicates),
        "linhas_validas": int(len(data)),
        "periodo_inicio": data["data_coleta"].min().strftime("%Y-%m-%d"),
        "periodo_fim": data["data_coleta"].max().strftime("%Y-%m-%d"),
        "ufs": int(data["uf"].nunique()),
        "municipios": int(data[["uf", "municipio"]].drop_duplicates().shape[0]),
        "combustiveis": int(data["combustivel"].nunique()),
        "observacao": (
            "O lote publicado no endereço oficial de 2025/1 foi rejeitado: "
            "o conteúdo observado cobre 2005/1. Há lacuna entre 2025-01-01 e 2025-06-30. "
            "Para 2026/2, foram usados mensais oficiais e o recorte das quatro últimas semanas, "
            "pois o semestre consolidado ainda não estava publicado em 03/12/2026."
        ),
    }
    if write_report:
        QUALITY_PATH.parent.mkdir(parents=True, exist_ok=True)
        QUALITY_PATH.write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return data, report


def aggregate_for_training(data: pd.DataFrame) -> pd.DataFrame:
    keys = [
        "data_coleta",
        "uf",
        "municipio",
        "combustivel",
        "bandeira",
        "ano",
        "mes",
        "dia_ordinal",
    ]
    return (
        data.groupby(keys, observed=True, as_index=False)
        .agg(preco=("preco", "mean"), observacoes=("preco", "size"))
        .sort_values("data_coleta")
        .reset_index(drop=True)
    )


def ascii_key(*parts: str) -> str:
    joined = "|".join(parts)
    return unicodedata.normalize("NFKD", joined).encode("ascii", "ignore").decode()

