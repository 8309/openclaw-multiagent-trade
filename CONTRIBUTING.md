# Contributing

Thanks for contributing.

## Principles

- Keep the repository keyless-first by default
- Preserve contract boundaries between data, research, risk, execution, and paper-runtime layers
- Do not add live-money trading paths to the public default workflow
- Prefer small, reviewable changes with clear docs updates when behavior changes

## Before Opening a PR

Run the trading-layer checks:

```bash
cd trading
make docs-check contract-validate
```

If you changed runtime behavior, also run the affected test targets under `trading/tests/`.

## Documentation Expectations

Update docs when you change:

- public commands
- repository layout
- contract IDs or catalogs
- paper-trading or capture boundaries
- platform blueprint assumptions

## Out of Scope for Public Contributions

- personal host paths
- private VM state
- committed runtime capture data
- exchange keys or secret-bearing defaults
