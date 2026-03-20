# Inspector Review Artifacts

| Path | Review Purpose | Pass Criteria |
| --- | --- | --- |
| `docs/boundaries/prohibited-scope.md` | Confirm prohibited scope | All six exact prohibited-scope statements are present |
| `docs/boundaries/deterministic-execution-boundary.md` | Confirm execution boundary | Interface-only rule is explicit |
| `docs/review/boundary-proof.md` | Confirm allowed vs prohibited scope | Each package and service has explicit boundary proof |
| `docs/review/deterministic-execution-proof.md` | Confirm execution/research separation | Execution remains interface-only and structurally separate |
| `docs/review/ci-proof.md` | Confirm CI scope | Only the four allowed CI purposes exist |
