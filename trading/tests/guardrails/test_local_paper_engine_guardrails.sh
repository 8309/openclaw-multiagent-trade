#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CAPTURE="${REPO_ROOT}/services/binance-live-capture/run.sh"
ENGINE="${REPO_ROOT}/services/local-paper-engine/run.sh"
TMP_DIR="$(mktemp -d)"

cleanup() {
  rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

"${CAPTURE}" capture-fixture "${REPO_ROOT}/fixtures/binance-live-capture/sample-stream.json" --capture-id paper-engine-guardrail-capture --repo-root "${REPO_ROOT}" --replace >/dev/null

if BINANCE_API_KEY=dummy "${ENGINE}" simulate "${REPO_ROOT}/fixtures/local-paper-engine/strategies/sample-paper.json" "${REPO_ROOT}/services/binance-live-capture/captures/paper-engine-guardrail-capture" --session-id guarded-paper-session --repo-root "${REPO_ROOT}" --replace >/dev/null 2>"${TMP_DIR}/credentials.err"; then
  echo "expected credential rejection in local-paper mode" >&2
  exit 1
fi
grep -Fq "must not run with exchange credentials configured" "${TMP_DIR}/credentials.err"

if "${ENGINE}" simulate "${REPO_ROOT}/fixtures/local-paper-engine/strategies/sample-paper.json" "${REPO_ROOT}/services/binance-live-capture/captures/does-not-exist" --session-id missing-capture-session --repo-root "${REPO_ROOT}" --replace >/dev/null 2>"${TMP_DIR}/capture.err"; then
  echo "expected missing capture failure" >&2
  exit 1
fi
grep -Fq "capture session does not exist" "${TMP_DIR}/capture.err"

echo "TEST_LOCAL_PAPER_ENGINE_GUARDRAILS_OK"
