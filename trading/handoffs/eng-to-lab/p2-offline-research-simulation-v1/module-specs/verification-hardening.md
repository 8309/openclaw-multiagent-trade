# Verification Hardening

Work ID: `p2-offline-research-simulation-v1`
Packet: `verification-hardening`

## Intent

Harden Phase 2 verification so later turns and operators can trust a single end-to-end check.

This packet must:

1. add a second valid fixture, `stress-run`
2. add overwrite-protection coverage for replay run roots
3. add host-side artifact-promotion tests
4. expose a single host entrypoint:
   - `codex-trade-runtime phase2-verify`
5. route `codex-stack-check full` through the hardened Phase 2 verification path

## Required Interface

- VM verification:
  - `make phase2-vm-verify`
  - `bash scripts/verify-trade-vm.sh`
- Host verification:
  - `codex-trade-runtime phase2-verify`
- Full stack:
  - `codex-stack-check full`

## Guardrails

- each rerunnable sample/stress command must work cleanly with overwrite protection in place
- guardrail failures must be explicit, not warning-only
- host artifact promotion tests must not depend on manual cleanup

## Packet Boundary

Out of scope for this packet:

- new runtime services
- paper trading
- live venue integration
