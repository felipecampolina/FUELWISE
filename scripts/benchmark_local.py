"""Measure HTTP latency against a running local FuelWise server."""

from __future__ import annotations

import argparse
import json
import statistics
import time
import urllib.request
from pathlib import Path


def request_json(url: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"} if data else {},
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.load(response)


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(len(ordered) * fraction))
    return ordered[index]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    options = request_json(f"{args.url}/api/options")["opcoes"]
    uf = sorted(options)[0]
    city = sorted(options[uf])[0]
    fuel = sorted(options[uf][city])[0]
    payload = {"uf": uf, "municipio": city, "combustivel": fuel}
    durations = []
    for _ in range(args.requests):
        start = time.perf_counter()
        request_json(f"{args.url}/api/predict", payload)
        durations.append(time.perf_counter() - start)
    result = {
        "requisicoes": len(durations),
        "media_ms": round(statistics.mean(durations) * 1000, 2),
        "p95_ms": round(percentile(durations, 0.95) * 1000, 2),
        "max_ms": round(max(durations) * 1000, 2),
        "criterio_p95_ate_3s": percentile(durations, 0.95) <= 3,
        "ambiente": "localhost, chamadas sequenciais, servidor Python ThreadingHTTPServer",
    }
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    print(rendered)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

