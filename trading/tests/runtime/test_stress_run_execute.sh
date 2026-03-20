#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
MANIFEST="${REPO_ROOT}/fixtures/replay-runner/stress-run/manifest.json"
RUN_ROOT="${REPO_ROOT}/services/replay-runner/runs/stress-run"
TMP_DIR="$(mktemp -d)"
RESULT_JSON="${TMP_DIR}/stress-execute-result.json"

cleanup() {
  rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

"${REPO_ROOT}/services/replay-runner/run.sh" execute "${MANIFEST}" --replace --json > "${RESULT_JSON}"

python3 - "${RESULT_JSON}" "${RUN_ROOT}" <<'PY'
from __future__ import annotations

import json
from pathlib import Path
import sys

result_path = Path(sys.argv[1])
run_root = Path(sys.argv[2])

result = json.loads(result_path.read_text(encoding="utf-8"))
assert result["ok"] is True
assert Path(result["runRoot"]) == run_root

status = json.loads((run_root / "status.json").read_text(encoding="utf-8"))
assert status["state"] == "complete"

risk_result = json.loads((run_root / "risk-check-result.json").read_text(encoding="utf-8"))
assert risk_result["result"] == "pass"
assert risk_result["policy_id"] == "phase2-stress-risk-policy"
assert risk_result["violations"] == []

execution_result = json.loads((run_root / "execution-simulation-report.json").read_text(encoding="utf-8"))
assert execution_result["final_state"] == "simulated"
assert execution_result["intent_id"] == "stress-intent-001"

evaluation_report = json.loads((run_root / "evaluation-report.json").read_text(encoding="utf-8"))
assert evaluation_report["status"] == "complete"
assert evaluation_report["metrics"]["event_count"] == 3
PY

echo "TEST_STRESS_RUN_EXECUTE_OK"
