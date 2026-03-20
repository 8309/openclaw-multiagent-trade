# Artifact Promotion Acceptance

Work ID: `p2-offline-research-simulation-v1`
Packet: `artifact-promotion`

## Pass Criteria

- `codex-trade-runtime pull-runs sample-run --replace` copies the approved run bundle to `artifacts/offline-runs/sample-run/`
- the promoted bundle contains exactly:
  - `plan.json`
  - `status.json`
  - `evaluation-template.json`
  - `research-run.json`
  - `risk-check-result.json`
  - `execution-simulation-report.json`
  - `evaluation-report.json`
- extra files in the remote run root are not copied to the host

## Negative Cases

These must all fail closed:

- overwrite without `--replace`
- promotion of `risk-breach-run`
- promotion of `invalid-execution-run`
- invalid run id input

## Verification Requirement

The packet is not complete until:

- host-side promotion tests pass
- VM-side runtime checks still pass
- the temporary continuity records are updated with:
  - files touched
  - commands run
  - verification results
  - next packet
