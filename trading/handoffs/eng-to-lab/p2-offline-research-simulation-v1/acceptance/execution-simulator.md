# Execution Simulator Acceptance

Work ID: `p2-offline-research-simulation-v1`
Packet: `execution-simulator`

## Pass Criteria

- `./services/execution-simulator/run.sh simulate ./services/replay-runner/runs/sample-run` succeeds after preparation and risk evaluation
- `sample-run` writes `execution-simulation-report.json`
- `execution-simulation-report.json` uses contract `execution-simulation-report/v1`
- `sample-run` integrated execution still succeeds and keeps writing `evaluation-report.json`

## Negative Cases

These must all fail closed:

- `invalid-execution-run` invalidates the run and does not write `evaluation-report.json`
- simulator rejects run roots outside `services/replay-runner/runs/`
- simulator rejects a run root without `plan.json`
- simulator rejects a run root without `risk-check-result.json`

## Verification Requirement

The packet is not complete until:

- local repo-side checks pass
- VM-side verification in `codex-trade-vm` passes
- packets 1 and 2 remain green
- temporary continuity records are updated with:
  - files touched
  - commands run
  - verification results
  - next packet
