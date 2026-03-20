# Offline Run Execution Acceptance

Work ID: `p2-offline-research-simulation-v1`
Packet: `offline-run-execution`

## Pass Criteria

- `./services/replay-runner/run.sh execute ./fixtures/replay-runner/sample-run/manifest.json` succeeds
- `sample-run` writes:
  - `plan.json`
  - `status.json`
  - `evaluation-template.json`
  - `research-run.json`
  - `evaluation-report.json`
- `status.json` ends with `state: complete`
- `research-run.json` uses contract `offline-research-run/v1`
- `evaluation-report.json` uses contract `evaluation-report/v1`

## Negative Cases

These must all fail closed:

- invalid contract fixture
- missing input fixture
- path escape fixture
- output path guard fixture

## Verification Requirement

The packet is not complete until:

- local repo-side checks pass
- VM-side verification in `codex-trade-vm` passes
- temporary continuity records are updated with:
  - files touched
  - commands run
  - verification results
  - next packet
