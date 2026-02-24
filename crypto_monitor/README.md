# 加密货币监控工具（完整框架）

这是一个可直接运行的监控系统框架，默认只监控 **SPACE**，并包含：

- 后台采集引擎（定时拉取行情）
- SQLite 持久化（价格历史 + 告警事件）
- HTTP API（查询数据/创建告警）
- Web 仪表盘（实时价格、走势、告警）
- 可扩展多币种配置

## 快速启动

```bash
python3 crypto_monitor/main.py
```

默认地址：`http://localhost:8080`

## 环境变量

- `CM_HOST`：默认 `0.0.0.0`
- `CM_PORT`：默认 `8080`
- `CM_POLL_SECONDS`：轮询间隔秒，默认 `20`
- `CM_DB_PATH`：数据库路径，默认 `crypto_monitor/monitor.db`
- `CM_QUOTE_CURRENCY`：报价币种，默认 `usd`
- `CM_ASSETS`：监控币种列表，默认 `SPACE:space`

> 示例：
>
> `CM_ASSETS="SPACE:space,ETH:ethereum,BTC:bitcoin"`

## API

- `GET /api/health`
- `GET /api/assets`
- `GET /api/latest?symbol=SPACE`
- `GET /api/history?symbol=SPACE&limit=120`
- `POST /api/alerts`
  - JSON: `{"symbol":"SPACE", "side":"above|below", "threshold":1.23}`
- `GET /api/alerts/events`

## 说明

- 优先使用 CoinGecko 接口获取真实价格。
- 当外部接口不可用或币种 ID 不存在时，自动切换到 mock 数据，保证系统持续可演示、可联调。
