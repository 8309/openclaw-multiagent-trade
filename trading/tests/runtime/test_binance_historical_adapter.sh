#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ADAPTER="${REPO_ROOT}/services/binance-historical-adapter/run.sh"
TMP_DIR="$(mktemp -d)"
RESULT_DIR="${TMP_DIR}/results"
mkdir -p "${RESULT_DIR}"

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
base = tmp_root / "data" / "futures" / "um" / "daily" / "aggTrades"

for symbol in ("BTCUSDT", "ETHUSDT"):
    target_dir = base / symbol
    target_dir.mkdir(parents=True, exist_ok=True)
    csv_path = repo_root / "fixtures" / "binance-historical-adapter" / f"{symbol}-aggTrades-2026-03-10.csv"
    zip_path = target_dir / f"{symbol}-aggTrades-2026-03-10.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(csv_path.name, csv_path.read_text(encoding="utf-8"))
PY

BASE_URL="file://${TMP_DIR}/data/futures/um/daily/aggTrades"

"${ADAPTER}" sync BTCUSDT 2026-03-10 2026-03-10 --base-url "${BASE_URL}" --repo-root "${REPO_ROOT}" --replace --json > "${RESULT_DIR}/btc.json"
"${ADAPTER}" sync ETHUSDT 2026-03-10 2026-03-10 --base-url "${BASE_URL}" --repo-root "${REPO_ROOT}" --replace --json > "${RESULT_DIR}/eth.json"

python3 - "${REPO_ROOT}" "${RESULT_DIR}/btc.json" "${RESULT_DIR}/eth.json" <<'PY'
from __future__ import annotations

import json
from pathlib import Path
import sys

repo_root = Path(sys.argv[1])

for result_file, symbol in zip(sys.argv[2:], ("BTCUSDT", "ETHUSDT"), strict=True):
    result = json.loads(Path(result_file).read_text(encoding="utf-8"))
    assert result["ok"] is True
    manifest_path = Path(result["datasetManifestPath"])
    assert manifest_path.is_file()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["contractId"] == "binance-historical-dataset-manifest/v1"
    assert manifest["symbol"] == symbol
    assert manifest["event_count"] == 3
    normalized_path = repo_root / manifest["normalized_events_path"]
    assert normalized_path.is_file()
    events = [json.loads(line) for line in normalized_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(events) == 3
    assert all(event["event"] == "trade" for event in events)
    assert all(event["symbol"] == symbol for event in events)
PY

echo "TEST_BINANCE_HISTORICAL_ADAPTER_OK"
