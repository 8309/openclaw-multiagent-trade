#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ADAPTER="${REPO_ROOT}/services/binance-historical-adapter/run.sh"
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

if "${ADAPTER}" sync BTCUSDT 2026-03-10 2026-03-11 --base-url "${BASE_URL}" --repo-root "${REPO_ROOT}" --replace >/dev/null 2>"${TMP_DIR}/missing.err"; then
  echo "expected incomplete historical coverage failure" >&2
  exit 1
fi
grep -Fq "incomplete historical dataset coverage" "${TMP_DIR}/missing.err"

if "${ADAPTER}" sync SOLUSDT 2026-03-10 2026-03-10 --base-url "${BASE_URL}" --repo-root "${REPO_ROOT}" --replace >/dev/null 2>"${TMP_DIR}/symbol.err"; then
  echo "expected unsupported symbol failure" >&2
  exit 1
fi
grep -Fq "unsupported Phase 3 symbol" "${TMP_DIR}/symbol.err"

echo "TEST_BINANCE_HISTORICAL_ADAPTER_GUARDRAILS_OK"
