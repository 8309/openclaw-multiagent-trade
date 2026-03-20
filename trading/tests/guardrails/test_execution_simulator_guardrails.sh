#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
RUNNER="${REPO_ROOT}/services/replay-runner/run.sh"
RISK_EVALUATOR="${REPO_ROOT}/services/risk-policy-evaluator/run.sh"
SIMULATOR="${REPO_ROOT}/services/execution-simulator/run.sh"
INVALID_MANIFEST="${REPO_ROOT}/fixtures/replay-runner/invalid-execution-run/manifest.json"
INVALID_RUN_ROOT="${REPO_ROOT}/services/replay-runner/runs/invalid-execution-run"
TMP_DIR="$(mktemp -d)"
EMPTY_RUN_ROOT="$(mktemp -d "${REPO_ROOT}/services/replay-runner/runs/empty-execution-run.XXXXXX")"
NO_RISK_RUN_ROOT="${REPO_ROOT}/services/replay-runner/runs/sample-run"

cleanup() {
  rm -rf "${TMP_DIR}" "${EMPTY_RUN_ROOT}"
}
trap cleanup EXIT

rm -rf "${INVALID_RUN_ROOT}" "${NO_RISK_RUN_ROOT}"

if "${RUNNER}" execute "${INVALID_MANIFEST}" >"${TMP_DIR}/invalid-execution.out" 2>"${TMP_DIR}/invalid-execution.err"; then
  echo "expected replay-runner execute to fail on invalid execution transition" >&2
  exit 1
fi

if ! grep -Fq "execution simulation rejected offline run" "${TMP_DIR}/invalid-execution.err"; then
  echo "invalid execution failure text mismatch" >&2
  cat "${TMP_DIR}/invalid-execution.err" >&2
  exit 1
fi

python3 - "${INVALID_RUN_ROOT}" <<'PY'
from __future__ import annotations

import json
from pathlib import Path
import sys

run_root = Path(sys.argv[1])
status = json.loads((run_root / "status.json").read_text(encoding="utf-8"))
assert status["state"] == "invalidated"
assert status["failureReason"] == "execution-simulation-rejected"

execution_result = json.loads((run_root / "execution-simulation-report.json").read_text(encoding="utf-8"))
assert execution_result["final_state"] == "rejected"
assert execution_result["transition_log"][0]["status"] == "rejected"
assert not (run_root / "evaluation-report.json").exists()
PY

if "${SIMULATOR}" simulate "${REPO_ROOT}" >"${TMP_DIR}/execution-path.out" 2>"${TMP_DIR}/execution-path.err"; then
  echo "expected execution simulator to reject a run root outside services/replay-runner/runs/" >&2
  exit 1
fi

if ! grep -Fq "run root must stay under services/replay-runner/runs/" "${TMP_DIR}/execution-path.err"; then
  echo "execution simulator path guard failure text mismatch" >&2
  cat "${TMP_DIR}/execution-path.err" >&2
  exit 1
fi

if "${SIMULATOR}" simulate "${EMPTY_RUN_ROOT}" >"${TMP_DIR}/execution-empty.out" 2>"${TMP_DIR}/execution-empty.err"; then
  echo "expected execution simulator to reject a run root without plan.json" >&2
  exit 1
fi

if ! grep -Fq "run root missing plan.json" "${TMP_DIR}/execution-empty.err"; then
  echo "execution simulator missing plan failure text mismatch" >&2
  cat "${TMP_DIR}/execution-empty.err" >&2
  exit 1
fi

"${RUNNER}" prepare "${REPO_ROOT}/fixtures/replay-runner/sample-run/manifest.json" >/dev/null
if "${SIMULATOR}" simulate "${NO_RISK_RUN_ROOT}" >"${TMP_DIR}/execution-norisk.out" 2>"${TMP_DIR}/execution-norisk.err"; then
  echo "expected execution simulator to reject a run root without risk-check-result.json" >&2
  exit 1
fi

if ! grep -Fq "run root missing risk-check-result.json" "${TMP_DIR}/execution-norisk.err"; then
  echo "execution simulator missing risk result failure text mismatch" >&2
  cat "${TMP_DIR}/execution-norisk.err" >&2
  exit 1
fi

echo "TEST_EXECUTION_SIMULATOR_GUARDRAILS_OK"
