from __future__ import annotations

import threading
import time

from .config import Settings
from .provider import PriceProvider
from .store import PriceRow, Store


class MonitorEngine:
    def __init__(self, settings: Settings, store: Store, provider: PriceProvider):
        self.settings = settings
        self.store = store
        self.provider = provider
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2)

    def _run_loop(self) -> None:
        while not self._stop.is_set():
            for asset in self.settings.assets:
                quote = self.provider.fetch_quote(asset)
                self.store.insert_price(
                    PriceRow(
                        symbol=quote.symbol,
                        price=quote.price,
                        change_24h=quote.change_24h,
                        volume_24h=quote.volume_24h,
                        ts=quote.ts,
                    )
                )
                self._trigger_alerts(quote.symbol, quote.price, quote.ts)
            self._stop.wait(self.settings.poll_seconds)

    def _trigger_alerts(self, symbol: str, price: float, ts: int) -> None:
        for alert in self.store.active_alerts(symbol):
            side = alert["side"]
            threshold = float(alert["threshold"])
            hit = (side == "above" and price >= threshold) or (side == "below" and price <= threshold)
            if hit:
                self.store.insert_alert_event(alert_id=int(alert["id"]), symbol=symbol, trigger_price=price, ts=ts)
                self.store.close_alert(int(alert["id"]))
