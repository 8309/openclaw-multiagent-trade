#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CAPTURE="${REPO_ROOT}/services/binance-live-capture/run.sh"
FIXTURE="${REPO_ROOT}/fixtures/binance-live-capture/sample-stream.json"
TMP_DIR="$(mktemp -d)"
TEST_REPO_ROOT="${TMP_DIR}/repo"

cleanup() {
  rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

mkdir -p "${TEST_REPO_ROOT}"

if BINANCE_API_KEY=dummy "${CAPTURE}" record-loop BTCUSDT --fixture "${FIXTURE}" --chunk-seconds 1 --sleep-seconds 0 --max-chunks 1 --capture-prefix "guardrail-creds-$$" --repo-root "${TEST_REPO_ROOT}" >/dev/null 2>"${TMP_DIR}/creds.err"; then
  echo "expected credential guardrail failure" >&2
  exit 1
fi
grep -Fq "must not run with exchange credentials configured" "${TMP_DIR}/creds.err"

if "${CAPTURE}" record-loop BTCUSDT --fixture "${FIXTURE}" --chunk-seconds 0 --sleep-seconds 0 --max-chunks 1 --capture-prefix "guardrail-seconds-$$" --repo-root "${TEST_REPO_ROOT}" >/dev/null 2>"${TMP_DIR}/seconds.err"; then
  echo "expected chunk-seconds validation failure" >&2
  exit 1
fi
grep -Fq "chunk_seconds must be positive" "${TMP_DIR}/seconds.err"

if "${CAPTURE}" record-loop 'BAD/SYM' --fixture "${FIXTURE}" --chunk-seconds 1 --sleep-seconds 0 --max-chunks 1 --capture-prefix "guardrail-symbol-$$" --repo-root "${TEST_REPO_ROOT}" >/dev/null 2>"${TMP_DIR}/symbol.err"; then
  echo "expected symbol validation failure" >&2
  exit 1
fi
grep -Fq "unsupported Phase 3 symbol" "${TMP_DIR}/symbol.err"

BROKEN_PREFIX="guardrail-broken-$$"
if "${CAPTURE}" record-loop BTCUSDT --fixture "${REPO_ROOT}/fixtures/binance-live-capture/broken-sequence-stream.json" --chunk-seconds 1 --sleep-seconds 0 --max-chunks 1 --capture-prefix "${BROKEN_PREFIX}" --repo-root "${TEST_REPO_ROOT}" >/dev/null 2>"${TMP_DIR}/broken.err"; then
  echo "expected broken recorder failure" >&2
  exit 1
fi
grep -Fq "broken depth sequence" "${TMP_DIR}/broken.err"

python3 - "${TEST_REPO_ROOT}" "${BROKEN_PREFIX}" <<'PY'
from __future__ import annotations

import json
from pathlib import Path
import sys

repo_root = Path(sys.argv[1])
prefix = sys.argv[2]
captures_root = repo_root / "services" / "binance-live-capture" / "captures"
matches = sorted(path for path in captures_root.iterdir() if path.name.startswith(prefix))
assert matches, "expected broken capture directory"
quality_path = matches[-1] / "capture-quality.json"
assert quality_path.is_file(), "expected failed chunk quality artifact"
quality = json.loads(quality_path.read_text(encoding="utf-8"))
assert quality["classification"] == "failed"
assert quality["depth_usable"] is False
assert "depth_sequence" in quality["cause_codes"]

incident_log = repo_root / "services" / "binance-live-capture" / "incidents" / "incidents.jsonl"
rows = []
if incident_log.is_file():
    for line in incident_log.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rows.append(json.loads(line))
assert any(row.get("capture_id", "").startswith(prefix) and row.get("kind") == "depth_sequence" for row in rows)
PY

echo "TEST_BINANCE_LIVE_RECORDER_GUARDRAILS_OK"
