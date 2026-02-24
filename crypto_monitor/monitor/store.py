from __future__ import annotations

import sqlite3
import threading
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class PriceRow:
    symbol: str
    price: float
    change_24h: float | None
    volume_24h: float | None
    ts: int


class Store:
    def __init__(self, db_path: str):
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        self._init_tables()

    def _init_tables(self) -> None:
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS prices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    price REAL NOT NULL,
                    change_24h REAL,
                    volume_24h REAL,
                    ts INTEGER NOT NULL
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL CHECK(side IN ('above', 'below')),
                    threshold REAL NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS alert_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alert_id INTEGER NOT NULL,
                    symbol TEXT NOT NULL,
                    trigger_price REAL NOT NULL,
                    ts INTEGER NOT NULL,
                    FOREIGN KEY(alert_id) REFERENCES alerts(id)
                )
                """
            )

    def insert_price(self, row: PriceRow) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO prices(symbol, price, change_24h, volume_24h, ts) VALUES (?, ?, ?, ?, ?)",
                (row.symbol, row.price, row.change_24h, row.volume_24h, row.ts),
            )

    def latest(self, symbol: str) -> dict[str, Any] | None:
        with self._lock:
            r = self._conn.execute(
                "SELECT symbol, price, change_24h, volume_24h, ts FROM prices WHERE symbol=? ORDER BY ts DESC LIMIT 1",
                (symbol,),
            ).fetchone()
        return dict(r) if r else None

    def history(self, symbol: str, limit: int = 120) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT symbol, price, change_24h, volume_24h, ts FROM prices WHERE symbol=? ORDER BY ts DESC LIMIT ?",
                (symbol, limit),
            ).fetchall()
        return [dict(r) for r in reversed(rows)]

    def create_alert(self, symbol: str, side: str, threshold: float) -> int:
        with self._lock, self._conn:
            cur = self._conn.execute(
                "INSERT INTO alerts(symbol, side, threshold, is_active) VALUES (?, ?, ?, 1)",
                (symbol, side, threshold),
            )
            return int(cur.lastrowid)

    def active_alerts(self, symbol: str) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, symbol, side, threshold FROM alerts WHERE symbol=? AND is_active=1",
                (symbol,),
            ).fetchall()
        return [dict(r) for r in rows]

    def close_alert(self, alert_id: int) -> None:
        with self._lock, self._conn:
            self._conn.execute("UPDATE alerts SET is_active=0 WHERE id=?", (alert_id,))

    def insert_alert_event(self, alert_id: int, symbol: str, trigger_price: float, ts: int) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO alert_events(alert_id, symbol, trigger_price, ts) VALUES (?, ?, ?, ?)",
                (alert_id, symbol, trigger_price, ts),
            )

    def recent_alert_events(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT alert_id, symbol, trigger_price, ts FROM alert_events ORDER BY ts DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]
