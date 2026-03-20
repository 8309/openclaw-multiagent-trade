# Runtime Tests

Runtime tests validate:
- the positive offline execution path for `services/replay-runner/`
- the direct positive path for `services/risk-policy-evaluator/`
- the direct positive path for `services/execution-simulator/`
- the additional adverse-but-valid `stress-run` execution path used for Phase 2 verification hardening
- the keyless Binance historical sync path
- the trade-driven historical backtest path
- the keyless Binance live-capture path
- the local paper-engine positive path
