# data-contracts

Defines canonical data and replay contracts only. No execution logic, venue connectivity, or runtime trading behavior belongs here.

## Current Contents

- `catalog.json`: canonical index of contract IDs to on-disk files
- `contracts/perp-event-stream.v1.json`: offline perpetual-futures market-data stream contract
- `contracts/offline-replay-manifest.v1.json`: replay manifest contract used by `services/replay-runner/`
- `contracts/binance-historical-dataset-manifest.v1.json`: public Binance historical dataset manifest contract
- `contracts/binance-live-capture-session.v1.json`: public Binance live-capture session manifest contract

## Current Contract IDs

- `perp-event-stream/v1`
- `offline-replay-manifest/v1`
- `binance-historical-dataset-manifest/v1`
- `binance-live-capture-session/v1`

## Notes

- The catalog is the source of truth for contract lookup in Phase 1.
- These contracts are local-only and intended for offline replay and validation workflows.
- No keyed account endpoints, order placement, or execution runtime behavior belongs in this package.
- Public Binance market-data metadata for keyless historical sync and live capture is allowed in Phase 3.
