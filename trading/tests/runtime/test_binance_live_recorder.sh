#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CAPTURE="${REPO_ROOT}/services/binance-live-capture/run.sh"
FIXTURE="${REPO_ROOT}/fixtures/binance-live-capture/sample-stream.json"
TMP_DIR="$(mktemp -d)"
TEST_REPO_ROOT="${TMP_DIR}/repo"
PREFIX="recorder-test-$$"
RESULT_JSON="${TMP_DIR}/recorder.json"

cleanup() {
  rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

mkdir -p "${TEST_REPO_ROOT}"

"${CAPTURE}" record-loop BTCUSDT \
  --fixture "${FIXTURE}" \
  --chunk-seconds 1 \
  --sleep-seconds 0 \
  --max-chunks 2 \
  --capture-prefix "${PREFIX}" \
  --repo-root "${TEST_REPO_ROOT}" \
  --json > "${RESULT_JSON}"

python3 - "${TEST_REPO_ROOT}" "${RESULT_JSON}" "${PREFIX}" <<'PY'
from __future__ import annotations

import json
from pathlib import Path
import sys

repo_root = Path(sys.argv[1])
result = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
prefix = sys.argv[3]

assert result["ok"] is True
assert result["state"] == "complete"
assert result["capturesCompleted"] == 2

state_path = Path(result["statePath"])
assert state_path.is_file()
state = json.loads(state_path.read_text(encoding="utf-8"))
assert state["symbol"] == "BTCUSDT"
assert state["state"] == "complete"
assert state["captures_completed"] >= 2
assert state["fixture_mode"] is True
assert state["quality_state"] == "healthy"
assert state["last_quality_classification"] == "good"
assert "last_quality_path" in state
assert state["consecutive_failures"] == 0
assert "current_snapshot_refresh_count" in state
assert "current_reconnect_count" in state
live_observation = state["live_observation"]
assert live_observation["symbol"] == "BTCUSDT"
assert live_observation["display_price"] == 100.3
assert live_observation["best_bid"] == 100.2
assert live_observation["best_ask"] == 100.35
assert live_observation["mark_price"] == 100.32
last_success = state["last_success"]
assert Path(last_success["capture_session_path"]).is_file()
assert Path(last_success["capture_quality_path"]).is_file()
quality = json.loads(Path(last_success["capture_quality_path"]).read_text(encoding="utf-8"))
assert quality["classification"] == "good"
assert quality["depth_usable"] is True

captures_root = repo_root / "services" / "binance-live-capture" / "captures"
matches = sorted(path for path in captures_root.iterdir() if path.name.startswith(prefix))
assert len(matches) == 2
PY

echo "TEST_BINANCE_LIVE_RECORDER_OK"
