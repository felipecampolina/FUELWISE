"""Download the exact official ANP batches used by the academic MVP."""

from __future__ import annotations

import sys
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fuelwise.config import DATASETS, RAW_DIR  # noqa: E402


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for spec in DATASETS:
        target = RAW_DIR / spec["filename"]
        if target.exists():
            print(f"Já existe: {target.name}")
            continue
        print(f"Baixando {spec['url']}")
        with requests.get(spec["url"], stream=True, timeout=120) as response:
            response.raise_for_status()
            with target.open("wb") as output:
                for chunk in response.iter_content(1024 * 1024):
                    output.write(chunk)
        print(f"Salvo: {target}")
    print("Downloads concluídos. O treinamento validará schema e período de cada lote.")


if __name__ == "__main__":
    main()

