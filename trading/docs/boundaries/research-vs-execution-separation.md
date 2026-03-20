# Research vs Execution Separation

- Research concerns live under `packages/research-contracts/`
- Deterministic execution concerns live under `packages/deterministic-execution-contracts/`
- The two packages must remain separate in responsibility and file ownership
- `services/replay-runner/` may consume research, risk, and execution contracts for offline replay and simulation only, but must not consume execution contracts for venue control
- `packages/research-contracts/` define experiment metadata and evaluation artifacts only
- `packages/deterministic-execution-contracts/` define interface-only execution intent and state-machine boundaries only
