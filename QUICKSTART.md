# Quickstart

This quickstart is optimized for a first external reader who wants to understand the project and run a small end-to-end path without exchange keys.

## 1. Create the environment

The trading layer ships an environment file at `trading/environment.trade.yml`.

With `micromamba`:

```bash
cd trading
micromamba env create -f environment.trade.yml
```

## 2. Validate the repository surface

```bash
cd trading
micromamba run -n crypto-trade-env bash -lc 'make docs-check contract-validate'
```

This verifies:

- docs structure
- contract catalogs
- repository boundaries

## 3. Run a small historical sample

```bash
cd trading
micromamba run -n crypto-trade-env bash -lc 'make binance-historical-sync-sample backtest-run'
```

This uses curated sample input and produces a backtest bundle under ignored runtime directories.

## 4. Run the local paper path on fixtures

```bash
cd trading
micromamba run -n crypto-trade-env bash -lc 'make live-capture-fixture local-paper-simulate'
```

This exercises:

- normalized capture input
- local paper order simulation
- paper logs and reconciliation artifacts

## 5. Explore the architecture

After the first run, read:

- [README.md](README.md)
- [trading/README.md](trading/README.md)
- [platform/README.md](platform/README.md)
- [docs/repo-map.md](docs/repo-map.md)

## Notes

- The public repository keeps only curated fixtures, not real runtime captures or private operator history.
- Live public Binance market-data connectivity is supported by the codebase, but the quickstart deliberately starts with fixture-backed examples.
- No exchange credentials are required for this quickstart.
