# Strategy Context

## Market Thesis

Phase 1 established the repository boundaries, contract families, VM runtime split, and a preparation-only replay path. The next step is not venue integration; it is a more realistic offline research loop that can evaluate deterministic ideas against local replay data with strong failure boundaries.

The repository must continue to support a single-venue perpetual futures research program, but the work in this phase remains offline and synthetic. The point is to improve research rigor and execution design quality before any future paper-trading phase is considered.

## Program Context

- reuse the current VM topology
- keep `codex-dev-vm` for orchestration and `codex-trade-vm` for runtime execution
- preserve the existing contract-family separation
- prefer deterministic artifacts over narrative-only outputs
