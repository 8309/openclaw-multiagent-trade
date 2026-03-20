# binance-historical-adapter

Public Binance historical data only.

This service downloads public Binance USDⓈ-M aggTrade archives, normalizes them into replay-ready JSONL, and writes a dataset manifest for keyless Phase 3 backtests.

It must not use `USER_DATA` or `TRADE` endpoints.
It must not place orders, access keyed account state, or require Binance credentials.
