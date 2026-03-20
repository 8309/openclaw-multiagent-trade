# replay-runner

Offline replay only. This service must not connect to any real venue and must not imply paper-trading or live-trading control.

## Scope

- validate offline replay manifests
- resolve contract bindings from `packages/data-contracts/catalog.json`
- resolve research boundary contracts from `packages/research-contracts/catalog.json`
- inspect local fixture inputs
- create a local replay plan, status file, and evaluation template under `services/replay-runner/runs/`
- execute a strict offline replay run and write approved run artifacts

## Prohibited

- no live or paper-trading control
- no venue adapters
- no network clients
- no real market connectivity

## Usage

```bash
./services/replay-runner/run.sh validate-manifest ./fixtures/replay-runner/sample-run/manifest.json
./services/replay-runner/run.sh plan ./fixtures/replay-runner/sample-run/manifest.json --json
./services/replay-runner/run.sh prepare ./fixtures/replay-runner/sample-run/manifest.json --replace
./services/replay-runner/run.sh execute ./fixtures/replay-runner/sample-run/manifest.json --replace
```

`prepare` and `execute` protect non-empty run roots by default. Use `--replace` only when you intend to overwrite an existing offline run bundle.

## Contract Binding

Replay manifests must declare:

- a relative path to `packages/data-contracts/catalog.json`
- a market-data contract ID
- a replay-manifest contract ID
- a relative path to `packages/research-contracts/catalog.json`
- a research-run contract ID
- an evaluation-report contract ID
- a relative path to `packages/risk-policy-contracts/catalog.json`
- a risk-envelope contract ID
- a risk-check-result contract ID
- a relative path to `packages/deterministic-execution-contracts/catalog.json`
- an execution-intent contract ID
- an execution-state-machine contract ID
- an execution-simulation-report contract ID

Phase 1 currently expects:

- `perp-event-stream/v1`
- `offline-replay-manifest/v1`
- `offline-research-run/v1`
- `evaluation-report/v1`
- `risk-envelope/v1`
- `risk-check-result/v1`
- `execution-intent/v1`
- `execution-state-machine/v1`
- `execution-simulation-report/v1`

## Approved Run Artifacts

The execute path may write only these artifacts under the declared run root:

- `plan.json`
- `status.json`
- `evaluation-template.json`
- `research-run.json`
- `risk-check-result.json`
- `execution-simulation-report.json`
- `evaluation-report.json`

Only successful runs with this exact approved artifact set may be promoted to the host-side `artifacts/offline-runs/` review location.
