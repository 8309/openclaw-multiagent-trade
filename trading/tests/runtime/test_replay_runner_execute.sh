#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
MANIFEST="${REPO_ROOT}/fixtures/replay-runner/sample-run/manifest.json"
RUN_ROOT="${REPO_ROOT}/services/replay-runner/runs/sample-run"
TMP_DIR="$(mktemp -d)"
RESULT_JSON="${TMP_DIR}/execute-result.json"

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

required = [
    "plan.json",
    "status.json",
    "evaluation-template.json",
    "research-run.json",
    "risk-check-result.json",
    "execution-simulation-report.json",
    "evaluation-report.json",
]
for name in required:
    assert (run_root / name).is_file(), name

status = json.loads((run_root / "status.json").read_text(encoding="utf-8"))
assert status["state"] == "complete"

research_run = json.loads((run_root / "research-run.json").read_text(encoding="utf-8"))
assert research_run["contractId"] == "offline-research-run/v1"
assert research_run["run_id"] == "sample-run"
summary = research_run["summary"]
assert summary["event_count"] == 3
assert summary["input_count"] == 1
assert summary["trade_event_count"] == 2
assert summary["book_snapshot_count"] == 1
assert summary["symbol_count"] == 1

evaluation_report = json.loads((run_root / "evaluation-report.json").read_text(encoding="utf-8"))
assert evaluation_report["contractId"] == "evaluation-report/v1"
assert evaluation_report["status"] == "complete"
metrics = evaluation_report["metrics"]
assert metrics["event_count"] == 3
assert metrics["input_count"] == 1
assert metrics["trade_event_count"] == 2
assert metrics["book_snapshot_count"] == 1
assert metrics["symbol_count"] == 1

risk_result = json.loads((run_root / "risk-check-result.json").read_text(encoding="utf-8"))
assert risk_result["contractId"] == "risk-check-result/v1"
assert risk_result["result"] == "pass"
assert risk_result["policy_id"] == "phase2-sample-risk-policy"
assert risk_result["violations"] == []

execution_result = json.loads((run_root / "execution-simulation-report.json").read_text(encoding="utf-8"))
assert execution_result["contractId"] == "execution-simulation-report/v1"
assert execution_result["final_state"] == "simulated"
assert execution_result["intent_id"] == "sample-intent-001"
assert len(execution_result["transition_log"]) == 2
PY

echo "TEST_REPLAY_RUNNER_EXECUTE_OK"
