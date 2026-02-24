from __future__ import annotations

import json
import random
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass

from .config import Asset


@dataclass
class Quote:
    symbol: str
    price: float
    change_24h: float | None
    volume_24h: float | None
    ts: int
    source: str


class PriceProvider:
    def __init__(self, quote_currency: str = "usd"):
        self.quote_currency = quote_currency.lower()
        self._mock_prices: dict[str, float] = {}

    def fetch_quote(self, asset: Asset) -> Quote:
        params = {
            "ids": asset.coingecko_id,
            "vs_currencies": self.quote_currency,
            "include_24hr_change": "true",
            "include_24hr_vol": "true",
        }
        url = "https://api.coingecko.com/api/v3/simple/price?" + urllib.parse.urlencode(params)

        try:
            with urllib.request.urlopen(url, timeout=8) as response:
                payload = json.loads(response.read().decode("utf-8"))
            item = payload.get(asset.coingecko_id)
            if not item or self.quote_currency not in item:
                raise ValueError("asset not found in API response")

            return Quote(
                symbol=asset.symbol,
                price=float(item[self.quote_currency]),
                change_24h=item.get(f"{self.quote_currency}_24h_change"),
                volume_24h=item.get(f"{self.quote_currency}_24h_vol"),
                ts=int(time.time()),
                source="coingecko",
            )
        except Exception:
            # API 获取不到时自动降级到模拟数据，保障监控服务不中断。
            base = self._mock_prices.get(asset.symbol, random.uniform(0.5, 3.0))
            drift = random.uniform(-0.03, 0.03)
            next_price = max(0.0001, base * (1 + drift))
            self._mock_prices[asset.symbol] = next_price
            return Quote(
                symbol=asset.symbol,
                price=round(next_price, 6),
                change_24h=drift * 100,
                volume_24h=random.uniform(5_000, 50_000),
                ts=int(time.time()),
                source="mock-fallback",
            )
