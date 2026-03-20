# Verification Hardening Acceptance

Work ID: `p2-offline-research-simulation-v1`
Packet: `verification-hardening`

## Pass Criteria

- `stress-run` executes successfully and writes the approved success artifacts
- replay-runner refuses a non-empty existing run root unless `--replace` is passed
- `codex-trade-runtime phase2-verify` passes
- `codex-stack-check full` passes through the hardened Phase 2 path

## Negative Cases

These must all fail closed:

- replay-runner overwrite attempt without `--replace`
- failed run promotion attempts
- invalid run id passed to artifact promotion

## Verification Requirement

The packet is not complete until:

- all packet 1 through 5 tests are green
- the continuity records mark all five packets complete
- permanent docs are updated to reflect the hardened Phase 2 verification path
