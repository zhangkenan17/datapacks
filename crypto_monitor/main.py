from __future__ import annotations

from monitor.config import load_settings
from monitor.engine import MonitorEngine
from monitor.provider import PriceProvider
from monitor.server import make_server
from monitor.store import Store


def main() -> None:
    settings = load_settings()
    store = Store(settings.database_path)
    provider = PriceProvider(settings.quote_currency)
    engine = MonitorEngine(settings=settings, store=store, provider=provider)
    engine.start()

    server = make_server(settings.host, settings.port, settings=settings, store=store)
    print(f"Crypto monitor running on http://{settings.host}:{settings.port}")
    print(f"Monitoring: {', '.join(a.symbol for a in settings.assets)}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        engine.stop()
        server.server_close()


if __name__ == "__main__":
    main()
