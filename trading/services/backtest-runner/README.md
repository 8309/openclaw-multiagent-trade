# backtest-runner

Trade-driven historical backtests only.

This service consumes a normalized Binance historical dataset manifest, simulates a deterministic historical strategy, and writes report, order, fill, PnL, and reconciliation artifacts.

It must not connect to any keyed Binance endpoint.
It must not use `USER_DATA` or `TRADE` endpoints.
