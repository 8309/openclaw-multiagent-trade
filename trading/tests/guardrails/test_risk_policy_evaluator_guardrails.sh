#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
RUNNER="${REPO_ROOT}/services/replay-runner/run.sh"
EVALUATOR="${REPO_ROOT}/services/risk-policy-evaluator/run.sh"
BREACH_MANIFEST="${REPO_ROOT}/fixtures/replay-runner/risk-breach-run/manifest.json"
BREACH_RUN_ROOT="${REPO_ROOT}/services/replay-runner/runs/risk-breach-run"
TMP_DIR="$(mktemp -d)"
EMPTY_RUN_ROOT="$(mktemp -d "${REPO_ROOT}/services/replay-runner/runs/empty-run.XXXXXX")"

cleanup() {
  rm -rf "${TMP_DIR}" "${EMPTY_RUN_ROOT}"
}
trap cleanup EXIT

rm -rf "${BREACH_RUN_ROOT}"

if "${RUNNER}" execute "${BREACH_MANIFEST}" >"${TMP_DIR}/risk-breach.out" 2>"${TMP_DIR}/risk-breach.err"; then
  echo "expected replay-runner execute to fail on risk breach" >&2
  exit 1
fi

if ! grep -Fq "risk policy rejected offline run" "${TMP_DIR}/risk-breach.err"; then
  echo "risk breach failure text mismatch" >&2
  cat "${TMP_DIR}/risk-breach.err" >&2
  exit 1
fi

python3 - "${BREACH_RUN_ROOT}" <<'PY'
from __future__ import annotations

import json
from pathlib import Path
import sys

run_root = Path(sys.argv[1])
status = json.loads((run_root / "status.json").read_text(encoding="utf-8"))
assert status["state"] == "invalidated"
assert status["failureReason"] == "risk-policy-rejected"

risk_result = json.loads((run_root / "risk-check-result.json").read_text(encoding="utf-8"))
assert risk_result["result"] == "fail"
assert len(risk_result["violations"]) == 3
assert not (run_root / "evaluation-report.json").exists()
PY

if "${EVALUATOR}" evaluate "${REPO_ROOT}" >"${TMP_DIR}/risk-path.out" 2>"${TMP_DIR}/risk-path.err"; then
  echo "expected risk evaluator to reject a run root outside services/replay-runner/runs/" >&2
  exit 1
fi

if ! grep -Fq "run root must stay under services/replay-runner/runs/" "${TMP_DIR}/risk-path.err"; then
  echo "risk evaluator path guard failure text mismatch" >&2
  cat "${TMP_DIR}/risk-path.err" >&2
  exit 1
fi

if "${EVALUATOR}" evaluate "${EMPTY_RUN_ROOT}" >"${TMP_DIR}/risk-empty.out" 2>"${TMP_DIR}/risk-empty.err"; then
  echo "expected risk evaluator to reject a run root without plan.json" >&2
  exit 1
fi

if ! grep -Fq "run root missing plan.json" "${TMP_DIR}/risk-empty.err"; then
  echo "risk evaluator missing plan failure text mismatch" >&2
  cat "${TMP_DIR}/risk-empty.err" >&2
  exit 1
fi

echo "TEST_RISK_POLICY_EVALUATOR_GUARDRAILS_OK"
