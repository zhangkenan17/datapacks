from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .config import Settings
from .store import Store


class AppHandler(BaseHTTPRequestHandler):
    store: Store
    settings: Settings
    static_dir = Path(__file__).resolve().parent.parent / "static"

    def _json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)

        if parsed.path == "/":
            content = (self.static_dir / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return

        if parsed.path == "/api/health":
            self._json({"ok": True})
            return

        if parsed.path == "/api/assets":
            self._json(
                {
                    "assets": [
                        {
                            "symbol": a.symbol,
                            "coingecko_id": a.coingecko_id,
                            "display_name": a.display_name,
                        }
                        for a in self.settings.assets
                    ]
                }
            )
            return

        if parsed.path == "/api/latest":
            query = parse_qs(parsed.query)
            symbol = query.get("symbol", [self.settings.assets[0].symbol])[0].upper()
            latest = self.store.latest(symbol)
            if latest is None:
                self._json({"error": "no data yet"}, 404)
            else:
                self._json({"latest": latest})
            return

        if parsed.path == "/api/history":
            query = parse_qs(parsed.query)
            symbol = query.get("symbol", [self.settings.assets[0].symbol])[0].upper()
            limit = int(query.get("limit", ["120"])[0])
            self._json({"history": self.store.history(symbol, max(1, min(1000, limit)))})
            return

        if parsed.path == "/api/alerts/events":
            self._json({"events": self.store.recent_alert_events()})
            return

        self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/alerts":
            payload = self._read_json()
            symbol = str(payload.get("symbol", "")).upper()
            side = str(payload.get("side", "")).lower()
            threshold = float(payload.get("threshold", 0))
            valid_symbols = {a.symbol for a in self.settings.assets}
            if symbol not in valid_symbols:
                self._json({"error": f"unknown symbol: {symbol}"}, 400)
                return
            if side not in {"above", "below"}:
                self._json({"error": "side must be above or below"}, 400)
                return
            alert_id = self.store.create_alert(symbol=symbol, side=side, threshold=threshold)
            self._json({"alert_id": alert_id}, 201)
            return

        self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)

    def log_message(self, format: str, *args) -> None:
        return


def make_server(host: str, port: int, settings: Settings, store: Store) -> ThreadingHTTPServer:
    class BoundHandler(AppHandler):
        pass

    BoundHandler.settings = settings
    BoundHandler.store = store
    return ThreadingHTTPServer((host, port), BoundHandler)
