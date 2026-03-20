# local-paper-engine

Local paper trading only.

This service simulates local paper orders, fills, PnL, and reconciliation from public Binance capture bundles or a bounded live public-data session.

It must not send orders to any venue.
It must not use `USER_DATA` or `TRADE` endpoints.
