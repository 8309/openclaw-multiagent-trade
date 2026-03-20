#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
MANIFEST="${REPO_ROOT}/fixtures/replay-runner/sample-run/manifest.json"
RUN_ROOT="${REPO_ROOT}/services/replay-runner/runs/sample-run"
TMP_DIR="$(mktemp -d)"
RESULT_JSON="${TMP_DIR}/risk-result.json"

cleanup() {
  rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

rm -rf "${RUN_ROOT}"
"${REPO_ROOT}/services/replay-runner/run.sh" prepare "${MANIFEST}" --replace >/dev/null
"${REPO_ROOT}/services/risk-policy-evaluator/run.sh" evaluate "${RUN_ROOT}" --json > "${RESULT_JSON}"

python3 - "${RESULT_JSON}" "${RUN_ROOT}" <<'PY'
from __future__ import annotations

import json
from pathlib import Path
import sys

result_path = Path(sys.argv[1])
run_root = Path(sys.argv[2])

result = json.loads(result_path.read_text(encoding="utf-8"))
assert Path(result["runRoot"]) == run_root
assert result["contractId"] == "risk-check-result/v1"
assert result["result"] == "pass"
assert result["policy_id"] == "phase2-sample-risk-policy"
assert result["violations"] == []

artifact = json.loads((run_root / "risk-check-result.json").read_text(encoding="utf-8"))
assert artifact["result"] == "pass"
assert artifact["checked_limits"]["max_position_notional"] == 50000
assert artifact["observed_values"]["position_notional"] == 12500
PY

echo "TEST_RISK_POLICY_EVALUATOR_OK"
