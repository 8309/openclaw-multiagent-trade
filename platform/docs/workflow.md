# Platform Workflow

## Research To Runtime

The project uses a deliberate separation between:

- research intent
- engineering translation
- runtime execution

The `trading/handoffs/` tree is the durable coordination surface between those phases.

## Operational Pattern

1. Define the work item and boundaries.
2. Translate that into engineering specs and acceptance criteria.
3. Run or verify the runtime inside the trading environment.
4. Observe recorder and paper-runtime health from the host-side monitor board.
5. Promote artifacts intentionally instead of treating runtime outputs as source files.

## Why The Monitor Board Matters

The monitor board is not the trading engine itself.

It exists so an operator can:

- watch recorder health
- inspect incidents and discontinuities
- view price and short-horizon movement context
- restart or acknowledge a recorder issue intentionally

That keeps oversight explicit instead of burying operational truth inside logs.
