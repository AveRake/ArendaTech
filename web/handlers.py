## @file handlers.py
#  @brief HTTP-обработчик веб-адаптера «АрендаТех»
#  @author Колганов И.А.
#  @date 2026-10-05
#  @version 2.0

import json
from http.server import BaseHTTPRequestHandler
from pathlib import Path

from src.domain import NotAvailableError, NotFoundError, ValidationError

INDEX_PATH = Path(__file__).with_name("index.html")


## @brief HTTP-обработчик
class RentalRequestHandler(BaseHTTPRequestHandler):
    server_version = "ArendaTech/2.0"

    def do_GET(self):
        app = self.server.app
        if self.path in ("/", "/index.html"):
            self._send_bytes(INDEX_PATH.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/models":
            self._send_json(200, {"models": app.catalog()})
        elif self.path == "/api/report":
            self._send_json(200, app.service.report().statistics())
        else:
            self._send_json(404, {"error": "Страница не найдена"})

    def do_POST(self):
        if self.path != "/api/requests":
            self._send_json(404, {"error": "Страница не найдена"})
            return
        try:
            status, body = self.server.app.create_request(self._read_json())
        except json.JSONDecodeError:
            status, body = 400, {"error": "Некорректный JSON"}
        except ValidationError as exc:
            status, body = 400, {"error": str(exc)}
        except NotAvailableError as exc:
            status, body = 409, {"error": str(exc)}
        except NotFoundError as exc:
            status, body = 404, {"error": str(exc)}
        self._send_json(status, body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", 0))
        if length > 100_000:
            raise ValidationError("Слишком большой запрос")
        return json.loads(self.rfile.read(length) or b"{}")

    def _send_json(self, status: int, payload: dict) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(data, "application/json; charset=utf-8", status)

    def _send_bytes(self, data: bytes, content_type: str,
                    status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        print(f"[web] {self.address_string()} {fmt % args}")
