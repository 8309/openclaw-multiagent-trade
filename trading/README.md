# Trading Layer

This directory contains the trading and research runtime layer for `openclaw-multiagent-trade`.

It is the codebase that owns:

- contract catalogs
- offline replay execution
- risk-policy evaluation
- deterministic execution simulation
- public Binance historical sync
- trade-driven backtesting
- public Binance live capture
- local paper trading

## Why This Layer Exists

The trading layer keeps domain logic and runtime behavior separate from host-specific control-plane concerns.

That split makes it easier to:

- reason about safety boundaries
- test runtime behavior in isolation
- publish the research/runtime system without bundling private workstation state

## Core Boundaries

- No live exchange credentials in repository files, examples, configs, or docs.
- No live-money order placement.
- No live-money venue trading.
- Public Binance market-data connectivity is allowed for keyless backtesting, capture, and local paper trading.
- No keyed exchange endpoints in the default keyless mode.
- No public infrastructure deployment.
- No discretionary LLM-controlled trading loop.

## Layout

- `packages/`
  - contracts and shared bootstrap definitions
- `services/`
  - runtime services and adapters
- `fixtures/`
  - curated sample inputs
- `tests/`
  - runtime, guardrail, docs, contract, and bootstrap checks
- `docs/`
  - architecture and boundary docs
- `handoffs/`
  - structured lab/engineering coordination artifacts

## First Walkthrough

Use this fixture-backed path to understand the layer quickly:

```bash
cd trading
micromamba run -n crypto-trade-env bash -lc 'make docs-check contract-validate'
micromamba run -n crypto-trade-env bash -lc 'make binance-historical-sync-sample backtest-run'
micromamba run -n crypto-trade-env bash -lc 'make live-capture-fixture local-paper-simulate'
```

That sequence covers:

- historical dataset normalization
- trade-driven backtesting
- normalized capture handling
- local paper simulation

## Runtime Data Policy

Runtime outputs are intentionally ignored by git.

The public repository keeps only:

- curated fixtures
- stable docs
- reproducible code paths

It does not keep:

- live recorder state
- capture archives
- backtest run directories
- local paper session outputs
