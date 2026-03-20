# Risk Policy Evaluator Acceptance

Work ID: `p2-offline-research-simulation-v1`
Packet: `risk-policy-evaluator`

## Pass Criteria

- `./services/risk-policy-evaluator/run.sh evaluate ./services/replay-runner/runs/sample-run` succeeds after preparation
- `sample-run` writes `risk-check-result.json`
- `risk-check-result.json` uses contract `risk-check-result/v1`
- `sample-run` integrated execution still succeeds and keeps writing `evaluation-report.json`

## Negative Cases

These must all fail closed:

- `risk-breach-run` invalidates the run and does not write `evaluation-report.json`
- evaluator rejects run roots outside `services/replay-runner/runs/`
- evaluator rejects a run root without `plan.json`

## Verification Requirement

The packet is not complete until:

- local repo-side checks pass
- VM-side verification in `codex-trade-vm` passes
- packet-1 checks are rerun and remain green
- temporary continuity records are updated with:
  - files touched
  - commands run
  - verification results
  - next packet
