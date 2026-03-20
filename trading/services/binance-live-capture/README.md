# binance-live-capture

Public Binance market-data capture only.

This service captures keyless Binance USDⓈ-M public market data, enforces snapshot-plus-diff-depth correctness, and writes raw plus normalized capture bundles.

Modes:
- `capture-fixture`
  - deterministic capture bundle generation from a fixture file
- `capture-live`
  - one bounded live public capture session
- `record-loop`
  - continuous bounded-chunk keyless recording for building our own depth history over time

Recorder runtime state lives under:
- `services/binance-live-capture/runtime/recorder-<symbol>.json`

Recorded capture bundles live under:
- `services/binance-live-capture/captures/`

It must not use `USER_DATA` or `TRADE` endpoints.
It must not place orders or require Binance credentials.
