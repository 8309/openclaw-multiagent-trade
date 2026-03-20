#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
RUNNER="${REPO_ROOT}/services/backtest-runner/run.sh"

run_expect_fail() {
  local label="$1"
  local expected="$2"
  local manifest="$3"
  local output

  if output="$("${RUNNER}" run "${manifest}" --repo-root "${REPO_ROOT}" 2>&1)"; then
    echo "expected failure for ${label}" >&2
    exit 1
  fi

  if ! grep -Fq "${expected}" <<<"${output}"; then
    echo "wrong failure for ${label}" >&2
    echo "${output}" >&2
    exit 1
  fi
}

run_expect_fail \
  "missing dataset manifest" \
  "dataset manifest does not exist" \
  "${REPO_ROOT}/fixtures/backtest-runner/missing-dataset-run/manifest.json"

run_expect_fail \
  "output path guard" \
  "manifest outputs.run_root must stay under services/backtest-runner/runs/" \
  "${REPO_ROOT}/fixtures/backtest-runner/output-path-guard-run/manifest.json"

echo "TEST_BACKTEST_RUNNER_GUARDRAILS_OK"
