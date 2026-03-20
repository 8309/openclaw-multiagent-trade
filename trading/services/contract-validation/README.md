# contract-validation

Validates schemas, docs, repository boundaries, and contract presence only. No deployment or venue runtime behavior belongs here.

## Scope

- validate required repository paths
- validate prohibited-scope statements
- validate service README boundary language
- validate the Phase 1 data, research, risk-policy, and deterministic-execution contract catalogs and documents
- emit structured local results only

## Prohibited

- no network calls
- no venue connectivity
- no runtime trading behavior
- no deployment logic

## Usage

```bash
./services/contract-validation/run.sh check
./services/contract-validation/run.sh check --json
./services/contract-validation/run.sh summary
```
