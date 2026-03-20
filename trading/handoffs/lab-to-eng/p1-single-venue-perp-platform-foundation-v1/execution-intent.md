# Execution Intent

## System Intent

This work item should define the first deterministic platform shape for the program. It should separate research, data, backtesting, risk policy, and deterministic execution into clean modules that can later evolve into paper trading and live systems without collapsing into one agent-driven runtime.

## Requested Component Families

- data contract layer
  - canonical market data, replay, and feature-ready datasets
- research/backtest boundary
  - repeatable input/output contract for experiments
- deterministic execution service boundary
  - state-machine-oriented service shape, not live implementation
- risk policy contract
  - enforceable limits and invalidation rules as an external interface
- platform bootstrap
  - repo, environment, and CI skeleton for the above components

## Required Design Direction

- keep LLM roles outside the final order loop
- make service interfaces explicit and auditable
- design for future staging and paper-trading promotion
- optimize for reviewability, replayability, and decomposition
