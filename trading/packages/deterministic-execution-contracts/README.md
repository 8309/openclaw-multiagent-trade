# deterministic-execution-contracts

This package is interface-only in Phase 1 and remains contract-only in Phase 2. It may contain interface definitions, schemas, state-machine notes, and report contracts only.

It must not contain venue adapters, network clients, runtime order handlers, strategy logic, or background workers.

## Current Contents

- `catalog.json`: canonical deterministic-execution contract index
- `contracts/execution-intent.v1.json`: interface contract for execution intent payloads
- `contracts/execution-state-machine.v1.json`: state-machine contract for the deterministic execution boundary
- `contracts/execution-simulation-report.v1.json`: offline execution simulation report contract
- `contracts/paper-order-log.v1.json`: local paper-order log contract
- `contracts/paper-fill-log.v1.json`: local paper-fill log contract
- `contracts/paper-pnl-report.v1.json`: local paper PnL report contract
- `contracts/paper-reconciliation-report.v1.json`: local paper reconciliation contract

## Current Contract IDs

- `execution-intent/v1`
- `execution-state-machine/v1`
- `execution-simulation-report/v1`
- `paper-order-log/v1`
- `paper-fill-log/v1`
- `paper-pnl-report/v1`
- `paper-reconciliation-report/v1`
