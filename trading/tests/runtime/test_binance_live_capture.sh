#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CAPTURE="${REPO_ROOT}/services/binance-live-capture/run.sh"
FIXTURE="${REPO_ROOT}/fixtures/binance-live-capture/sample-stream.json"
TMP_DIR="$(mktemp -d)"
TEST_REPO_ROOT="${TMP_DIR}/repo"
RESULT_JSON="${TMP_DIR}/capture.json"

cleanup() {
  rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

mkdir -p "${TEST_REPO_ROOT}"

"${CAPTURE}" capture-fixture "${FIXTURE}" --capture-id sample-capture --repo-root "${TEST_REPO_ROOT}" --replace --json > "${RESULT_JSON}"

python3 - "${RESULT_JSON}" <<'PY'
from __future__ import annotations

import json
from pathlib import Path
import sys

result = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
assert result["ok"] is True
session_path = Path(result["captureSessionPath"])
assert session_path.is_file()
quality_path = Path(result["captureQualityPath"])
assert quality_path.is_file()
session = json.loads(session_path.read_text(encoding="utf-8"))
quality = json.loads(quality_path.read_text(encoding="utf-8"))
assert session["contractId"] == "binance-live-capture-session/v1"
assert session["sequence_status"] == "ok"
counts = session["event_counts"]
assert counts["depth"] == 3
assert counts["aggTrade"] == 3
assert counts["bookTicker"] == 1
assert counts["markPrice"] == 1
assert counts["normalized_trade"] == 3
assert counts["normalized_book_snapshot"] == 3
assert quality["contractId"] == "binance-live-capture-quality/v1"
assert quality["classification"] == "good"
assert quality["depth_usable"] is True
assert quality["trade_usable"] is True
PY

"${CAPTURE}" capture-fixture "${REPO_ROOT}/fixtures/binance-live-capture/overlap-edge-stream.json" --capture-id overlap-edge --repo-root "${TEST_REPO_ROOT}" --replace >/dev/null

echo "TEST_BINANCE_LIVE_CAPTURE_OK"
