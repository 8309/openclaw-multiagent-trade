# Risk Envelope

## Hard Limits

- fail closed on contract mismatch
- fail closed on missing or unreadable inputs
- fail closed on absolute paths or repo-escape paths
- fail closed on output paths outside the declared run root
- fail closed on risk-policy rejection
- fail closed on invalid deterministic execution-state transitions
- do not add any exchange credentials, live connectivity, or paper-trading behavior

## Operational Safety

- keep the current rollback floor at `20260314-phase1-infra-baseline`
- do not weaken existing VM isolation
- do not introduce host networking changes
