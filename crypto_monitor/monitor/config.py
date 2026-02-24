from __future__ import annotations

import os
from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class Asset:
    symbol: str
    coingecko_id: str
    display_name: str


@dataclass(frozen=True)
class Settings:
    host: str = "0.0.0.0"
    port: int = 8080
    poll_seconds: int = 20
    database_path: str = "crypto_monitor/monitor.db"
    quote_currency: str = "usd"
    assets: tuple[Asset, ...] = ()


def load_settings() -> Settings:
    host = os.getenv("CM_HOST", "0.0.0.0")
    port = int(os.getenv("CM_PORT", "8080"))
    poll_seconds = int(os.getenv("CM_POLL_SECONDS", "20"))
    database_path = os.getenv("CM_DB_PATH", "crypto_monitor/monitor.db")
    quote_currency = os.getenv("CM_QUOTE_CURRENCY", "usd")

    # 当前按你的需求默认只监控 SPACE，一行环境变量即可扩展多个币种。
    # 例如: CM_ASSETS="SPACE:space,ETH:ethereum,BTC:bitcoin"
    raw_assets = os.getenv("CM_ASSETS", "SPACE:space")
    assets: List[Asset] = []
    for item in raw_assets.split(","):
        item = item.strip()
        if not item:
            continue
        parts = item.split(":")
        if len(parts) != 2:
            raise ValueError(f"Invalid CM_ASSETS entry: {item}")
        symbol, coingecko_id = parts
        assets.append(
            Asset(
                symbol=symbol.upper(),
                coingecko_id=coingecko_id.strip().lower(),
                display_name=symbol.upper(),
            )
        )

    return Settings(
        host=host,
        port=port,
        poll_seconds=poll_seconds,
        database_path=database_path,
        quote_currency=quote_currency,
        assets=tuple(assets),
    )
