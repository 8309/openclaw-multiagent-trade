#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
RUNNER="${REPO_ROOT}/services/replay-runner/run.sh"

run_expect_fail() {
  local label="$1"
  local expected_text="$2"
  local manifest_path="$3"
  local output

  if output="$("${RUNNER}" execute "${manifest_path}" 2>&1)"; then
    echo "expected failure for ${label}" >&2
    exit 1
  fi

  if ! grep -Fq "${expected_text}" <<<"${output}"; then
    echo "wrong failure for ${label}" >&2
    echo "${output}" >&2
    exit 1
  fi
}

run_expect_fail \
  "invalid contract" \
  "contract id not found in catalog" \
  "${REPO_ROOT}/fixtures/replay-runner/invalid-contract-run/manifest.json"

run_expect_fail \
  "missing input" \
  "input file does not exist" \
  "${REPO_ROOT}/fixtures/replay-runner/missing-input-run/manifest.json"

run_expect_fail \
  "path escape" \
  "unsafe manifest path" \
  "${REPO_ROOT}/fixtures/replay-runner/path-escape-run/manifest.json"

run_expect_fail \
  "output path guard" \
  "manifest outputs.run_root must stay under services/replay-runner/runs/" \
  "${REPO_ROOT}/fixtures/replay-runner/output-path-guard-run/manifest.json"

RUN_ROOT="${REPO_ROOT}/services/replay-runner/runs/sample-run"
rm -rf "${RUN_ROOT}"
"${RUNNER}" prepare "${REPO_ROOT}/fixtures/replay-runner/sample-run/manifest.json" --replace >/dev/null

run_expect_fail \
  "overwrite existing run root without replace" \
  "run root already exists and is not empty" \
  "${REPO_ROOT}/fixtures/replay-runner/sample-run/manifest.json"

echo "TEST_REPLAY_RUNNER_GUARDRAILS_OK"
