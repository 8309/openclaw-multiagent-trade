#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CAPTURE="${REPO_ROOT}/services/binance-live-capture/run.sh"
TMP_DIR="$(mktemp -d)"
TEST_REPO_ROOT="${TMP_DIR}/repo"

cleanup() {
  rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

mkdir -p "${TEST_REPO_ROOT}"

if "${CAPTURE}" capture-fixture "${REPO_ROOT}/fixtures/binance-live-capture/broken-sequence-stream.json" --capture-id broken-sequence --repo-root "${TEST_REPO_ROOT}" --replace >/dev/null 2>"${TMP_DIR}/sequence.err"; then
  echo "expected broken sequence failure" >&2
  exit 1
fi
grep -Fq "broken depth sequence" "${TMP_DIR}/sequence.err"

if "${CAPTURE}" capture-fixture "${REPO_ROOT}/fixtures/binance-live-capture/stale-stream.json" --capture-id stale-stream --repo-root "${TEST_REPO_ROOT}" --replace >/dev/null 2>"${TMP_DIR}/stale.err"; then
  echo "expected stale feed failure" >&2
  exit 1
fi
grep -Fq "stale live feed" "${TMP_DIR}/stale.err"

echo "TEST_BINANCE_LIVE_CAPTURE_GUARDRAILS_OK"
