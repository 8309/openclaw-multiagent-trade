#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
MANIFEST="${REPO_ROOT}/fixtures/replay-runner/sample-run/manifest.json"
RUN_ROOT="${REPO_ROOT}/services/replay-runner/runs/sample-run"
TMP_DIR="$(mktemp -d)"
RESULT_JSON="${TMP_DIR}/execution-result.json"

cleanup() {
  rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

rm -rf "${RUN_ROOT}"
"${REPO_ROOT}/services/replay-runner/run.sh" prepare "${MANIFEST}" --replace >/dev/null
"${REPO_ROOT}/services/risk-policy-evaluator/run.sh" evaluate "${RUN_ROOT}" >/dev/null
"${REPO_ROOT}/services/execution-simulator/run.sh" simulate "${RUN_ROOT}" --json > "${RESULT_JSON}"

python3 - "${RESULT_JSON}" "${RUN_ROOT}" <<'PY'
from __future__ import annotations

import json
from pathlib import Path
import sys

result_path = Path(sys.argv[1])
run_root = Path(sys.argv[2])

result = json.loads(result_path.read_text(encoding="utf-8"))
assert Path(result["runRoot"]) == run_root
assert result["contractId"] == "execution-simulation-report/v1"
assert result["intent_id"] == "sample-intent-001"
assert result["initial_state"] == "draft"
assert result["final_state"] == "simulated"
assert len(result["transition_log"]) == 2

artifact = json.loads((run_root / "execution-simulation-report.json").read_text(encoding="utf-8"))
assert artifact["final_state"] == "simulated"
assert artifact["transition_log"][0]["from"] == "draft"
assert artifact["transition_log"][0]["to"] == "validated"
assert artifact["transition_log"][1]["to"] == "simulated"
PY

echo "TEST_EXECUTION_SIMULATOR_OK"
