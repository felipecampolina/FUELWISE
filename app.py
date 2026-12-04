from __future__ import annotations

import json
import logging
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from fuelwise.config import LOG_DIR, STATIC_DIR
from fuelwise.service import InputError, PredictionService


LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.FileHandler(LOG_DIR / "fuelwise.log", encoding="utf-8"), logging.StreamHandler()],
)
LOGGER = logging.getLogger("fuelwise")


class FuelWiseHandler(BaseHTTPRequestHandler):
    service: PredictionService

    def log_message(self, format: str, *args: object) -> None:
        LOGGER.info("http client=%s " + format, self.client_address[0], *args)

    def _json(self, status: int, body: dict) -> None:
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def _static(self, relative: str) -> None:
        requested = (STATIC_DIR / relative).resolve()
        if STATIC_DIR.resolve() not in requested.parents and requested != STATIC_DIR.resolve():
            self._json(HTTPStatus.NOT_FOUND, {"erro": "Recurso não encontrado."})
            return
        if not requested.is_file():
            self._json(HTTPStatus.NOT_FOUND, {"erro": "Recurso não encontrado."})
            return
        payload = requested.read_bytes()
        content_type = mimetypes.guess_type(requested.name)[0] or "application/octet-stream"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type + ("; charset=utf-8" if content_type.startswith("text/") else ""))
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/api/health":
            self._json(HTTPStatus.OK, {"status": "ok", "versao_modelo": self.service.metadata["versao_modelo"]})
        elif path == "/api/options":
            self._json(HTTPStatus.OK, {"opcoes": self.service.options, "modelo": self.service.metadata})
        elif path in ("/", "/index.html"):
            self._static("index.html")
        elif path == "/favicon.ico":
            self._static("favicon.svg")
        else:
            self._static(path.lstrip("/"))

    def do_POST(self) -> None:  # noqa: N802
        if urlparse(self.path).path != "/api/predict":
            self._json(HTTPStatus.NOT_FOUND, {"erro": "Endpoint não encontrado."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 16_384:
                raise InputError("Corpo da requisição ausente ou muito grande.")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            self._json(HTTPStatus.OK, self.service.predict(payload))
        except (InputError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            self._json(HTTPStatus.BAD_REQUEST, {"erro": str(exc)})
        except Exception:
            LOGGER.exception("prediction_failed model=%s", self.service.metadata.get("versao_modelo"))
            self._json(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                {"erro": "Não foi possível concluir a estimativa. Tente novamente."},
            )


def run(host: str = "127.0.0.1", port: int = 8000) -> None:
    service = PredictionService.load()
    FuelWiseHandler.service = service
    server = ThreadingHTTPServer((host, port), FuelWiseHandler)
    LOGGER.info("FuelWise local em http://%s:%s model=%s", host, port, service.metadata["versao_modelo"])
    print(f"FuelWise disponível localmente em http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando FuelWise.")
    finally:
        server.server_close()


if __name__ == "__main__":
    import os

    # Local: 127.0.0.1:8000. Em nuvem (Render), PORT é definido pelo serviço e o
    # servidor passa a escutar em 0.0.0.0 para aceitar conexões externas.
    port_env = os.environ.get("PORT")
    default_host = "0.0.0.0" if port_env else "127.0.0.1"
    run(host=os.environ.get("HOST", default_host), port=int(port_env or "8000"))

