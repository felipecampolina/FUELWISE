from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
ARTIFACT_DIR = ROOT / "artifacts"
STATIC_DIR = ROOT / "web"
MODEL_PATH = ARTIFACT_DIR / "fuelwise_model.joblib"
METADATA_PATH = ARTIFACT_DIR / "model_metadata.json"
QUALITY_PATH = ARTIFACT_DIR / "data_quality_report.json"
LOG_DIR = ROOT / "logs"

RANDOM_SEED = 42
MODEL_VERSION = "fuelwise-1.1.1"
CLASSIFICATION_TOLERANCE = 0.05
LOW_COVERAGE_THRESHOLD = 20
RECENT_WINDOW_DAYS = 90

EXPECTED_COLUMNS = {
    "Estado - Sigla",
    "Municipio",
    "CNPJ da Revenda",
    "Produto",
    "Data da Coleta",
    "Valor de Venda",
    "Bandeira",
}

HISTORICAL_DATASETS = [
    {
        "filename": "anp-combustiveis-2024-02.zip",
        "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsas/ca/ca-2024-02.zip",
        "expected_start": "2024-07-01",
        "expected_end": "2024-12-31",
    },
    {
        "filename": "anp-combustiveis-2025-02.zip",
        "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsas/ca/ca-2025-02.zip",
        "expected_start": "2025-07-01",
        "expected_end": "2025-12-31",
    },
    {
        "filename": "anp-combustiveis-2026-01.zip",
        "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsas/ca/ca-2026-01.zip",
        "expected_start": "2026-01-01",
        "expected_end": "2026-06-30",
    },
]

CURRENT_2026_DATASETS = [
    {
        "filename": "anp-2026-07-diesel-gnv.csv",
        "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsan/2026/07-dados-abertos-precos-diesel-gnv.csv",
        "expected_start": "2026-07-01",
        "expected_end": "2026-07-31",
    },
    {
        "filename": "anp-2026-07-gasolina-etanol.csv",
        "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsan/2026/07-dados-abertos-precos-gasolina-etanol.csv",
        "expected_start": "2026-07-01",
        "expected_end": "2026-07-31",
    },
    {
        "filename": "anp-2026-08-diesel-gnv.csv",
        "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsan/2026/08-dados-abertos-precos-2026-08-diesel-gnv.csv",
        "expected_start": "2026-08-03",
        "expected_end": "2026-08-31",
    },
    {
        "filename": "anp-2026-08-gasolina-etanol.csv",
        "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsan/2026/08-dados-abertos-precos-2026-08-gasolina-etanol.csv",
        "expected_start": "2026-08-03",
        "expected_end": "2026-08-31",
    },
    {
        "filename": "anp-2026-09-diesel-gnv.csv",
        "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsan/2026/09-dados-abertos-precos-2026-09-diesel-gnv.csv",
        "expected_start": "2026-09-01",
        "expected_end": "2026-09-30",
    },
    {
        "filename": "anp-2026-09-gasolina-etanol.csv",
        "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsan/2026/09-dados-abertos-precos-2026-09-gasolina-etanol.csv",
        "expected_start": "2026-09-01",
        "expected_end": "2026-09-30",
    },
    {
        "filename": "anp-2026-10-diesel-gnv.csv",
        "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsan/2026/10-diesel-gnv.csv",
        "expected_start": "2026-10-01",
        "expected_end": "2026-10-30",
    },
    {
        "filename": "anp-2026-10-gasolina-etanol.csv",
        "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsan/2026/10-gasolina-etanol.csv",
        "expected_start": "2026-10-01",
        "expected_end": "2026-10-30",
    },
    {
        "filename": "anp-2026-ultimas-4-semanas-diesel-gnv.csv",
        "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/qus/ultimas-4-semanas-diesel-gnv.csv",
        "expected_start": "2026-11-02",
        "expected_end": "2026-11-27",
    },
    {
        "filename": "anp-2026-ultimas-4-semanas-gasolina-etanol.csv",
        "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/qus/ultimas-4-semanas-gasolina-etanol.csv",
        "expected_start": "2026-11-02",
        "expected_end": "2026-11-27",
    },
]

DATASETS = HISTORICAL_DATASETS + CURRENT_2026_DATASETS

