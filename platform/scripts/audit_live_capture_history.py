#!/usr/bin/env python3
from __future__ import annotations

import json
from datetime import UTC, datetime
import os
from pathlib import Path
import subprocess
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
TRADE_CMD = Path.home() / ".local" / "bin" / "codex-trade-runtime"
OUTPUT_ROOT = REPO_ROOT / "monitor-board" / "capture-audit"
ROTATION_GAP_THRESHOLD_SECONDS = 30.0
TRADING_REPO_ROOT = Path(
    os.environ.get(
        "TRADING_REPO_ROOT",
        str(Path.home() / "workspace" / "crypto-trading-program"),
    )
).expanduser()


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def run_trade_ssh(script: str) -> dict[str, Any]:
    completed = subprocess.run(
        [str(TRADE_CMD), "ssh", f"python3 - <<'PY'\n{script}\nPY"],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError((completed.stderr or completed.stdout).strip() or "trade VM SSH command failed")
    return json.loads(completed.stdout)


def collect_remote_snapshot() -> dict[str, Any]:
    repo_root_json = json.dumps(str(TRADING_REPO_ROOT))
    remote_script = f"""
from pathlib import Path
from datetime import datetime, timezone
import json

repo_root = Path({repo_root_json})
captures_root = repo_root / 'services' / 'binance-live-capture' / 'captures'
runtime_root = repo_root / 'services' / 'binance-live-capture' / 'runtime'
incidents_root = repo_root / 'services' / 'binance-live-capture' / 'incidents'

def read_json(path: Path):
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except Exception:
        return None
    return payload if isinstance(payload, dict) else None

def infer_event_window(path: Path):
    first_ts = None
    last_ts = None
    if not path.is_file():
        return first_ts, last_ts
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        try:
            payload = json.loads(line)
        except Exception:
            continue
        ts = payload.get('ts')
        if isinstance(ts, str):
            if first_ts is None:
                first_ts = ts
            last_ts = ts
    return first_ts, last_ts

captures = []
for session_path in sorted(captures_root.glob('*-auto-*/capture-session.json')):
    session = read_json(session_path)
    if not isinstance(session, dict):
        continue
    quality = read_json(session_path.parent / 'capture-quality.json')
    normalized_path = session_path.parent / 'normalized' / 'events.jsonl'
    first_ts, last_ts = infer_event_window(normalized_path)
    if isinstance(quality, dict):
        quality.setdefault('first_event_at', first_ts)
        quality.setdefault('last_event_at', last_ts)
    captures.append({
        'capture_id': session_path.parent.name,
        'symbol': session.get('symbol'),
        'capture_session_path': str(session_path),
        'quality': quality,
        'first_event_at': first_ts,
        'last_event_at': last_ts,
        'event_counts': session.get('event_counts', {}),
        'sequence_status': session.get('sequence_status'),
    })

runtime = []
for state_path in sorted(runtime_root.glob('recorder-*.json')):
    payload = read_json(state_path)
    if isinstance(payload, dict):
        payload['state_path'] = str(state_path)
        runtime.append(payload)

def read_jsonl(path: Path):
    rows = []
    if not path.is_file():
        return rows
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        try:
            payload = json.loads(line)
        except Exception:
            continue
        if isinstance(payload, dict):
            rows.append(payload)
    return rows

print(json.dumps({
    'captured_at': datetime.now(timezone.utc).isoformat(),
    'captures': captures,
    'runtime': runtime,
    'incidents': read_jsonl(incidents_root / 'incidents.jsonl'),
    'gaps': read_jsonl(incidents_root / 'gaps.jsonl'),
}))
"""
    return run_trade_ssh(remote_script)


def fallback_gap_classification(gap_seconds: float) -> str:
    if gap_seconds <= ROTATION_GAP_THRESHOLD_SECONDS:
        return "good_with_rotation_gap"
    return "gap_detected"


def inferred_gap_cause(gap_seconds: float) -> str:
    if gap_seconds <= ROTATION_GAP_THRESHOLD_SECONDS:
        return "historical rotation gap inferred from capture timing"
    return "historical discontinuity inferred from capture timing; no durable per-gap record existed yet"


def classification_success(classification: str) -> bool:
    return classification in {"good", "good_with_rotation_gap", "degraded"}


def infer_capture_quality(capture: dict[str, Any]) -> dict[str, Any]:
    event_counts = capture.get("event_counts", {}) if isinstance(capture.get("event_counts"), dict) else {}
    sequence_status = capture.get("sequence_status")
    first_event_at = capture.get("first_event_at")
    last_event_at = capture.get("last_event_at")
    classification = "failed"
    depth_usable = False
    trade_usable = False
    cause_codes: list[str] = ["historical_inference"]
    if sequence_status == "ok" and event_counts.get("depth", 0) > 0 and event_counts.get("aggTrade", 0) > 0:
        classification = "good"
        depth_usable = True
        trade_usable = True
        if event_counts.get("bookTicker", 0) == 0:
            cause_codes.append("missing_bookticker")
            classification = "degraded"
        if event_counts.get("markPrice", 0) == 0:
            cause_codes.append("missing_markprice")
            classification = "degraded"
    return {
        "classification": classification,
        "depth_usable": depth_usable,
        "trade_usable": trade_usable,
        "cause_codes": cause_codes,
        "first_event_at": first_event_at,
        "last_event_at": last_event_at,
    }


def analyze(snapshot: dict[str, Any]) -> dict[str, Any]:
    captures = [item for item in snapshot.get("captures", []) if isinstance(item, dict)]
    runtime = [item for item in snapshot.get("runtime", []) if isinstance(item, dict)]
    incidents = [item for item in snapshot.get("incidents", []) if isinstance(item, dict)]
    gaps = [item for item in snapshot.get("gaps", []) if isinstance(item, dict)]

    runtime_by_symbol: dict[str, dict[str, Any]] = {}
    for item in runtime:
        symbol = item.get("symbol")
        if isinstance(symbol, str):
            runtime_by_symbol[symbol] = item

    captures_by_symbol: dict[str, list[dict[str, Any]]] = {}
    captures_by_id: dict[str, dict[str, Any]] = {}
    for capture in captures:
        symbol = capture.get("symbol")
        if not isinstance(symbol, str):
            continue
        quality = capture.get("quality") if isinstance(capture.get("quality"), dict) else infer_capture_quality(capture)
        capture["quality"] = quality
        capture["first_event_at"] = quality.get("first_event_at")
        capture["last_event_at"] = quality.get("last_event_at")
        capture["classification"] = quality.get("classification")
        capture["depth_usable"] = quality.get("depth_usable")
        capture["trade_usable"] = quality.get("trade_usable")
        captures_by_symbol.setdefault(symbol, []).append(capture)
        capture_id = capture.get("capture_id")
        if isinstance(capture_id, str):
            captures_by_id[capture_id] = capture

    gap_pairs: set[tuple[str, str]] = set()
    confirmed_gaps: list[dict[str, Any]] = []
    for gap in gaps:
        from_id = gap.get("from_capture_id")
        to_id = gap.get("to_capture_id")
        symbol = gap.get("symbol")
        if not all(isinstance(value, str) for value in (from_id, to_id, symbol)):
            continue
        gap_pairs.add((from_id, to_id))
        confirmed_gaps.append(
            {
                "symbol": symbol,
                "from_capture_id": from_id,
                "to_capture_id": to_id,
                "from_last_event_at": gap.get("from_last_event_at"),
                "to_first_event_at": gap.get("to_first_event_at"),
                "gap_seconds": gap.get("gap_seconds"),
                "classification": gap.get("classification"),
                "cause": gap.get("cause"),
                "confidence": gap.get("confidence", "confirmed"),
            }
        )

    inferred_gaps: list[dict[str, Any]] = []
    for symbol, symbol_captures in captures_by_symbol.items():
        symbol_captures.sort(key=lambda item: str(item.get("first_event_at") or item.get("capture_id") or ""))
        previous: dict[str, Any] | None = None
        for capture in symbol_captures:
            if previous is None:
                previous = capture
                continue
            from_id = previous.get("capture_id")
            to_id = capture.get("capture_id")
            if not isinstance(from_id, str) or not isinstance(to_id, str) or (from_id, to_id) in gap_pairs:
                previous = capture
                continue
            previous_last = parse_iso(previous.get("last_event_at"))
            current_first = parse_iso(capture.get("first_event_at"))
            if previous_last is None or current_first is None:
                previous = capture
                continue
            gap_seconds = round((current_first - previous_last).total_seconds(), 3)
            if gap_seconds <= 0:
                previous = capture
                continue
            inferred_gaps.append(
                {
                    "symbol": symbol,
                    "from_capture_id": from_id,
                    "to_capture_id": to_id,
                    "from_last_event_at": previous.get("last_event_at"),
                    "to_first_event_at": capture.get("first_event_at"),
                    "gap_seconds": gap_seconds,
                    "classification": fallback_gap_classification(gap_seconds),
                    "cause": inferred_gap_cause(gap_seconds),
                    "confidence": "inferred",
                }
            )
            previous = capture

    all_gaps = sorted(
        [*confirmed_gaps, *inferred_gaps],
        key=lambda item: (str(item.get("symbol")), str(item.get("to_first_event_at"))),
    )
    discontinuities = [
        item for item in all_gaps if item.get("classification") == "gap_detected"
    ]

    active_faults: list[dict[str, Any]] = []
    recovered_faults: list[dict[str, Any]] = []
    for item in incidents:
        fault = {
            "incident_id": item.get("incident_id"),
            "symbol": item.get("symbol"),
            "kind": item.get("kind"),
            "severity": item.get("severity"),
            "capture_id": item.get("capture_id"),
            "message": item.get("message"),
            "started_at": item.get("started_at"),
            "resolved_at": item.get("resolved_at"),
            "continuity_broken": item.get("continuity_broken"),
            "depth_replay_valid_afterward": item.get("depth_replay_valid_afterward"),
        }
        if item.get("resolved_at") is None:
            active_faults.append(fault)
        else:
            recovered_faults.append(fault)

    symbol_reports: list[dict[str, Any]] = []
    for symbol in sorted(captures_by_symbol):
        symbol_captures = captures_by_symbol[symbol]
        symbol_gaps = [item for item in all_gaps if item.get("symbol") == symbol]
        runtime_state = runtime_by_symbol.get(symbol, {})
        classifications: dict[str, int] = {}
        good_chunks = 0
        latest_good_completed_at: str | None = None
        for capture in symbol_captures:
            classification = str(capture.get("classification") or "unknown")
            classifications[classification] = classifications.get(classification, 0) + 1
            if classification_success(classification):
                good_chunks += 1
                quality = capture.get("quality") if isinstance(capture.get("quality"), dict) else {}
                completed_at = quality.get("chunk_completed_at") or quality.get("last_event_at")
                if isinstance(completed_at, str):
                    latest_good_completed_at = completed_at
        completed_capture_count = len(symbol_captures)
        success_rate = round((good_chunks / completed_capture_count) * 100, 2) if completed_capture_count else 0.0
        discontinuity_seconds = round(
            sum(float(item.get("gap_seconds", 0.0) or 0.0) for item in symbol_gaps if item.get("classification") == "gap_detected"),
            3,
        )
        latest_capture = symbol_captures[-1] if symbol_captures else None
        latest_quality = latest_capture.get("quality") if latest_capture and isinstance(latest_capture.get("quality"), dict) else {}
        symbol_reports.append(
            {
                "symbol": symbol,
                "completed_capture_count": completed_capture_count,
                "latest_completed_capture_id": latest_capture.get("capture_id") if latest_capture else None,
                "latest_completed_classification": latest_quality.get("classification"),
                "latest_depth_usable": latest_quality.get("depth_usable"),
                "runtime_state": runtime_state.get("state"),
                "runtime_quality_state": runtime_state.get("quality_state"),
                "runtime_updated_at": runtime_state.get("updated_at"),
                "current_capture_id": runtime_state.get("current_capture_id"),
                "chunk_classifications": classifications,
                "chunk_success_rate_percent": success_rate,
                "discontinuity_seconds": discontinuity_seconds,
                "latest_good_completed_at": latest_good_completed_at,
                "gaps": symbol_gaps,
            }
        )

    return {
        "audit_generated_at": now_iso(),
        "rotation_gap_threshold_seconds": ROTATION_GAP_THRESHOLD_SECONDS,
        "source_captured_at": snapshot.get("captured_at"),
        "symbols": symbol_reports,
        "active_faults": active_faults,
        "recovered_faults": recovered_faults,
        "discontinuities": discontinuities,
        "all_gaps": all_gaps,
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Live Capture Audit",
        "",
        f"- Generated at: `{report['audit_generated_at']}`",
        f"- Trade-VM snapshot time: `{report['source_captured_at']}`",
        f"- Rotation gap threshold: `{report['rotation_gap_threshold_seconds']}s`",
        "",
        "## Summary",
        "",
        f"- Active faults: `{len(report['active_faults'])}`",
        f"- Recovered faults recorded: `{len(report['recovered_faults'])}`",
        f"- Total gaps recorded: `{len(report['all_gaps'])}`",
        f"- True discontinuities: `{len(report['discontinuities'])}`",
        "",
    ]

    if report["active_faults"]:
        lines.extend(["## Active Faults", ""])
        for item in report["active_faults"]:
            lines.extend(
                [
                    f"- `{item['symbol']}` `{item['kind']}` `{item['severity']}`",
                    f"  - incident id: `{item['incident_id']}`",
                    f"  - capture id: `{item['capture_id']}`",
                    f"  - message: {item['message']}",
                ]
            )
        lines.append("")

    if report["recovered_faults"]:
        lines.extend(["## Recovered Faults", ""])
        for item in report["recovered_faults"][-10:]:
            lines.extend(
                [
                    f"- `{item['symbol']}` `{item['kind']}` recovered",
                    f"  - incident id: `{item['incident_id']}`",
                    f"  - capture id: `{item['capture_id']}`",
                    f"  - message: {item['message']}",
                ]
            )
        lines.append("")

    if report["discontinuities"]:
        lines.extend(["## Discontinuities", ""])
        for item in report["discontinuities"]:
            lines.extend(
                [
                    f"- `{item['symbol']}` `{item['gap_seconds']}s` `{item['confidence']}`",
                    f"  - from `{item['from_capture_id']}` ending `{item['from_last_event_at']}`",
                    f"  - to `{item['to_capture_id']}` starting `{item['to_first_event_at']}`",
                    f"  - cause: {item['cause']}",
                ]
            )
        lines.append("")

    lines.extend(["## Per-Symbol Detail", ""])
    for symbol in report["symbols"]:
        lines.extend(
            [
                f"### {symbol['symbol']}",
                "",
                f"- Completed captures: `{symbol['completed_capture_count']}`",
                f"- Latest completed capture: `{symbol['latest_completed_capture_id']}`",
                f"- Latest classification: `{symbol['latest_completed_classification']}`",
                f"- Runtime state: `{symbol['runtime_state']}` / quality `{symbol['runtime_quality_state']}`",
                f"- Chunk success rate: `{symbol['chunk_success_rate_percent']}%`",
                f"- Discontinuity seconds recorded: `{symbol['discontinuity_seconds']}`",
            ]
        )
        if not symbol["gaps"]:
            lines.append("- No gap records yet.")
        else:
            for gap in symbol["gaps"][-10:]:
                lines.append(
                    f"- `{gap['classification']}` `{gap['gap_seconds']}s` `{gap['confidence']}` from `{gap['from_capture_id']}` to `{gap['to_capture_id']}`"
                )
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    snapshot = collect_remote_snapshot()
    report = analyze(snapshot)
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    json_path = OUTPUT_ROOT / "latest.json"
    md_path = OUTPUT_ROOT / "latest.md"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(report) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "ok": True,
                "json": str(json_path),
                "markdown": str(md_path),
                "discontinuities": len(report["discontinuities"]),
                "active_faults": len(report["active_faults"]),
                "recovered_faults": len(report["recovered_faults"]),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
