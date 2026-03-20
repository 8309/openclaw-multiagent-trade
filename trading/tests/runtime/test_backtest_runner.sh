#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ADAPTER="${REPO_ROOT}/services/binance-historical-adapter/run.sh"
RUNNER="${REPO_ROOT}/services/backtest-runner/run.sh"
TMP_DIR="$(mktemp -d)"

cleanup() {
  rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

python3 - "${REPO_ROOT}" "${TMP_DIR}" <<'PY'
from __future__ import annotations

import sys
from pathlib import Path
import zipfile

repo_root = Path(sys.argv[1])
tmp_root = Path(sys.argv[2])
base = tmp_root / "data" / "futures" / "um" / "daily" / "aggTrades" / "BTCUSDT"
base.mkdir(parents=True, exist_ok=True)
csv_path = repo_root / "fixtures" / "binance-historical-adapter" / "BTCUSDT-aggTrades-2026-03-10.csv"
with zipfile.ZipFile(base / "BTCUSDT-aggTrades-2026-03-10.zip", "w", compression=zipfile.ZIP_DEFLATED) as archive:
    archive.writestr(csv_path.name, csv_path.read_text(encoding="utf-8"))
PY

BASE_URL="file://${TMP_DIR}/data/futures/um/daily/aggTrades"
"${ADAPTER}" sync BTCUSDT 2026-03-10 2026-03-10 --base-url "${BASE_URL}" --repo-root "${REPO_ROOT}" --replace >/dev/null
"${RUNNER}" run "${REPO_ROOT}/fixtures/backtest-runner/sample-backtest/manifest.json" --repo-root "${REPO_ROOT}" --replace --json > "${TMP_DIR}/backtest.json"

python3 - "${TMP_DIR}/backtest.json" "${REPO_ROOT}" <<'PY'
from __future__ import annotations

import json
from pathlib import Path
import sys

result = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
repo_root = Path(sys.argv[2])

assert result["ok"] is True
run_root = Path(result["runRoot"])
required = [
    "plan.json",
    "status.json",
    "backtest-report.json",
    "paper-order-log.json",
    "paper-fill-log.json",
    "paper-pnl-report.json",
    "paper-reconciliation-report.json",
]
for name in required:
    assert (run_root / name).is_file(), name

report = json.loads((run_root / "backtest-report.json").read_text(encoding="utf-8"))
assert report["contractId"] == "trade-driven-backtest-report/v1"
assert report["mode_label"] == "trade-driven historical backtest"

pnl = json.loads((run_root / "paper-pnl-report.json").read_text(encoding="utf-8"))
assert pnl["contractId"] == "paper-pnl-report/v1"
assert pnl["net_pnl"] != 0
PY

echo "TEST_BACKTEST_RUNNER_OK"
