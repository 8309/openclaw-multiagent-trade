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

"${CAPTURE}" capture-fixture "${REPO_ROOT}/fixtures/binance-live-capture/sample-stream.json" --capture-id paper-engine-capture --repo-root "${REPO_ROOT}" --replace >/dev/null
"${ENGINE}" simulate "${REPO_ROOT}/fixtures/local-paper-engine/strategies/sample-paper.json" "${REPO_ROOT}/services/binance-live-capture/captures/paper-engine-capture" --session-id sample-paper-session --repo-root "${REPO_ROOT}" --replace --json > "${TMP_DIR}/paper.json"

python3 - "${TMP_DIR}/paper.json" <<'PY'
from __future__ import annotations

import json
from pathlib import Path
import sys

result = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
assert result["ok"] is True
session_root = Path(result["sessionRoot"])
required = [
    "status.json",
    "paper-order-log.json",
    "paper-fill-log.json",
    "paper-pnl-report.json",
    "paper-reconciliation-report.json",
]
for name in required:
    assert (session_root / name).is_file(), name

recon = json.loads((session_root / "paper-reconciliation-report.json").read_text(encoding="utf-8"))
assert recon["status"] == "balanced"
assert recon["open_position"] == 0
PY

echo "TEST_LOCAL_PAPER_ENGINE_OK"
