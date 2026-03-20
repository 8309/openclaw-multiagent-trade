# codex-trade-vm Role

`codex-trade-vm` is the trading/runtime experiment VM.

It is for:

- hosting the `crypto-trading-program` workspace in an isolated guest
- running the Phase 2 runtime services such as `replay-runner`, `risk-policy-evaluator`, and `execution-simulator`
- running the Phase 3 keyless services such as `binance-historical-adapter`, `backtest-runner`, `binance-live-capture`, and `local-paper-engine`
- running repository and contract checks such as `contract-validation`
- containing riskier runtime and network-facing experimentation away from the host

It is not for:

- running the main OpenClaw dashboard/gateway
- replacing the host control plane
- live-money trading

Operational expectation:

- this VM is accessed from the host over SSH
- day-to-day entrypoint from the host is `codex-trade-runtime`
- generated runtime artifacts should be treated as VM-local unless intentionally synced back to the host
