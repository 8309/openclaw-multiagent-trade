#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
from typing import Any
from urllib.parse import parse_qs, urlparse


REPO_ROOT = Path(__file__).resolve().parents[1]
STATIC_ROOT = REPO_ROOT / "monitor-board"
CONFIG_PATH = STATIC_ROOT / "config.json"
AUDIT_PATH = STATIC_ROOT / "capture-audit" / "latest.json"
ACK_PATH = STATIC_ROOT / "acknowledged-incidents.json"
TRADE_CMD = Path(os.environ.get("TRADE_RUNTIME_CMD", str(Path.home() / ".local" / "bin" / "codex-trade-runtime")))
DEV_CMD = Path(os.environ.get("DEV_OPENCLAW_CMD", str(Path.home() / ".local" / "bin" / "codex-dev-openclaw")))
DASHBOARD_URL = os.environ.get("OPENCLAW_DASHBOARD_URL", "http://localhost:18789/")
TUNNEL_SERVICE = os.environ.get("OPENCLAW_TUNNEL_SERVICE", "openclaw-dev-vm-tunnel.service")
TRADE_REPO_ROOT = os.environ.get(
    "TRADING_REPO_ROOT",
    str(Path.home() / "workspace" / "crypto-trading-program"),
)
DEFAULT_WATCHLIST = (
    {"symbol": "BTCUSDT", "chunkSeconds": 300},
    {"symbol": "ETHUSDT", "chunkSeconds": 300},
)
SYMBOL_RE = re.compile(r"^[A-Z0-9]{5,20}$")
PRICE_HISTORY_SECONDS = 180
PRICE_CHANGE_TARGET_SECONDS = 60
SAMPLER_INTERVAL_SECONDS = 15
PRICE_HISTORY: dict[str, list[dict[str, Any]]] = {}
PRICE_HISTORY_LOCK = threading.Lock()
SAMPLER_STOP = threading.Event()


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    normalized = value.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        return None


def load_json_file(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def load_latest_audit() -> dict[str, Any] | None:
    return load_json_file(AUDIT_PATH)


def load_acknowledged_incidents() -> set[str]:
    payload = load_json_file(ACK_PATH) or {}
    raw_ids = payload.get("incidentIds")
    if not isinstance(raw_ids, list):
        return set()
    return {str(item) for item in raw_ids if str(item).strip()}


def save_acknowledged_incidents(incident_ids: set[str]) -> None:
    ACK_PATH.write_text(
        json.dumps({"incidentIds": sorted(incident_ids), "updatedAt": now_iso()}, indent=2) + "\n",
        encoding="utf-8",
    )


def _is_same_capture(first: str | None, second: str | None) -> bool:
    return bool(first and second and first == second)


def command_result(args: list[str], *, timeout: int = 20) -> dict[str, Any]:
    try:
        completed = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        return {
            "ok": False,
            "returncode": None,
            "stdout": exc.stdout or "",
            "stderr": f"timeout after {timeout}s",
        }
    except FileNotFoundError as exc:
        return {
            "ok": False,
            "returncode": None,
            "stdout": "",
            "stderr": str(exc),
        }

    return {
        "ok": completed.returncode == 0,
        "returncode": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }


def normalize_symbol(raw: str) -> str:
    symbol = raw.strip().upper()
    if not SYMBOL_RE.fullmatch(symbol):
        raise ValueError("symbol must be 5-20 uppercase letters or digits")
    return symbol


def normalize_chunk_seconds(value: Any, *, default: int = 300) -> int:
    if value in {None, ""}:
        return default
    try:
        chunk_seconds = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("chunkSeconds must be an integer") from exc
    if chunk_seconds < 30:
        raise ValueError("chunkSeconds must be at least 30")
    return chunk_seconds


def load_watchlist() -> list[dict[str, Any]]:
    if not CONFIG_PATH.is_file():
        return [dict(item) for item in DEFAULT_WATCHLIST]
    try:
        payload = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return [dict(item) for item in DEFAULT_WATCHLIST]

    raw_watchlist = payload.get("watchlist")
    if not isinstance(raw_watchlist, list):
        return [dict(item) for item in DEFAULT_WATCHLIST]

    watchlist: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in raw_watchlist:
        if not isinstance(item, dict):
            continue
        symbol_value = item.get("symbol")
        if not isinstance(symbol_value, str):
            continue
        try:
            symbol = normalize_symbol(symbol_value)
            chunk_seconds = normalize_chunk_seconds(item.get("chunkSeconds"), default=300)
        except ValueError:
            continue
        if symbol in seen:
            continue
        seen.add(symbol)
        watchlist.append({"symbol": symbol, "chunkSeconds": chunk_seconds})

    if not watchlist:
        return [dict(item) for item in DEFAULT_WATCHLIST]
    return watchlist


def save_watchlist(watchlist: list[dict[str, Any]]) -> None:
    payload = {"watchlist": watchlist}
    CONFIG_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def upsert_watch_symbol(symbol: str, chunk_seconds: int) -> list[dict[str, Any]]:
    watchlist = load_watchlist()
    updated = False
    for item in watchlist:
        if item["symbol"] == symbol:
            item["chunkSeconds"] = chunk_seconds
            updated = True
            break
    if not updated:
        watchlist.append({"symbol": symbol, "chunkSeconds": chunk_seconds})
    save_watchlist(watchlist)
    return watchlist


def remove_watch_symbol(symbol: str) -> list[dict[str, Any]]:
    watchlist = [item for item in load_watchlist() if item["symbol"] != symbol]
    save_watchlist(watchlist)
    return watchlist


def _update_price_history(recorder: dict[str, Any]) -> None:
    live = recorder.get("liveObservation")
    if not isinstance(live, dict):
        return
    event_time = parse_iso(live.get("event_time"))
    display_price = live.get("display_price")
    if event_time is None or not isinstance(display_price, (int, float)):
        return

    sample = {
        "event_time": event_time,
        "event_time_iso": event_time.isoformat(),
        "display_price": float(display_price),
    }
    symbol = recorder["symbol"]
    with PRICE_HISTORY_LOCK:
        history = PRICE_HISTORY.setdefault(symbol, [])
        if history and history[-1]["event_time_iso"] == sample["event_time_iso"]:
            history[-1] = sample
        else:
            history.append(sample)
        cutoff = event_time.timestamp() - PRICE_HISTORY_SECONDS
        PRICE_HISTORY[symbol] = [item for item in history if item["event_time"].timestamp() >= cutoff]


def _annotate_price_change(recorder: dict[str, Any]) -> None:
    recorder["priceChangePermil"] = None
    recorder["priceChangeDirection"] = "neutral"
    recorder["priceChangeReferenceAt"] = None
    recorder["priceChangeReady"] = False

    live = recorder.get("liveObservation")
    if not isinstance(live, dict):
        return
    event_time = parse_iso(live.get("event_time"))
    display_price = live.get("display_price")
    if event_time is None or not isinstance(display_price, (int, float)):
        return

    _update_price_history(recorder)
    target_timestamp = event_time.timestamp() - PRICE_CHANGE_TARGET_SECONDS
    symbol = recorder["symbol"]
    with PRICE_HISTORY_LOCK:
        history = list(PRICE_HISTORY.get(symbol, []))

    reference: dict[str, Any] | None = None
    for item in history:
        if item["event_time"].timestamp() <= target_timestamp:
            reference = item
    if reference is None:
        return

    reference_price = float(reference["display_price"])
    if reference_price == 0:
        return

    current_price = float(display_price)
    permil = ((current_price - reference_price) / reference_price) * 1000
    recorder["priceChangePermil"] = round(permil, 3)
    recorder["priceChangeReferenceAt"] = reference["event_time_iso"]
    recorder["priceChangeReady"] = True
    if permil > 0:
        recorder["priceChangeDirection"] = "up"
    elif permil < 0:
        recorder["priceChangeDirection"] = "down"
    else:
        recorder["priceChangeDirection"] = "flat"


def parse_prefixed_json(output: str) -> tuple[dict[str, str], dict[str, Any] | None]:
    metadata: dict[str, str] = {}
    lines = [line for line in output.splitlines() if line.strip()]
    json_start = None
    for index, line in enumerate(lines):
        if line.lstrip().startswith("{"):
            json_start = index
            break
        if ":" in line:
            key, value = line.split(":", 1)
            metadata[key.strip()] = value.strip()
    payload = None
    if json_start is not None:
        payload = json.loads("\n".join(lines[json_start:]))
    return metadata, payload


def remote_cat(path: str) -> dict[str, Any]:
    return command_result(
        [
            str(TRADE_CMD),
            "ssh",
            f"cat {json.dumps(path)} 2>/dev/null || true",
        ]
    )


def remote_tail(path: str, *, lines: int = 30) -> dict[str, Any]:
    return command_result(
        [
            str(TRADE_CMD),
            "ssh",
            f"tail -n {lines} {json.dumps(path)} 2>/dev/null || true",
        ]
    )


def build_recorder(symbol: str, *, configured_chunk_seconds: int | None = None) -> dict[str, Any]:
    result = command_result([str(TRADE_CMD), "recorder-status", symbol], timeout=20)
    base: dict[str, Any] = {
        "symbol": symbol,
        "ok": result["ok"],
        "commandError": None if result["ok"] else (result["stderr"] or result["stdout"]).strip(),
        "process": "unknown",
        "state": "unknown",
        "chunkSeconds": configured_chunk_seconds,
        "sleepSeconds": None,
        "capturesCompleted": None,
        "qualityState": "unknown",
        "lastQualityClassification": None,
        "lastQuality": None,
        "lastQualityPath": None,
        "consecutiveFailures": 0,
        "restartCount": 0,
        "lastRestartReason": None,
        "lastIncidentId": None,
        "updatedAt": None,
        "secondsSinceUpdate": None,
        "currentCaptureId": None,
        "currentChunkStartedAt": None,
        "currentSnapshotRefreshCount": 0,
        "currentReconnectCount": 0,
        "lastSuccess": None,
        "lastSuccessSession": None,
        "lastError": None,
        "recoveredFromError": False,
        "liveObservation": None,
        "health": "error" if not result["ok"] else "unknown",
    }
    if not result["ok"]:
        return base

    metadata, payload = parse_prefixed_json(result["stdout"])
    if metadata.get("state") == "idle":
        base["process"] = "stopped"
        base["state"] = "idle"
        base["health"] = "warning"
        return base
    if payload is None:
        base["health"] = "error"
        base["commandError"] = "recorder-status returned no JSON payload"
        return base

    base["process"] = metadata.get("process", "unknown")
    base["state"] = payload.get("state", "unknown")
    base["chunkSeconds"] = payload.get("chunk_seconds")
    base["sleepSeconds"] = payload.get("sleep_seconds")
    base["capturesCompleted"] = payload.get("captures_completed")
    base["qualityState"] = payload.get("quality_state", "unknown")
    base["lastQualityClassification"] = payload.get("last_quality_classification")
    base["lastQualityPath"] = payload.get("last_quality_path")
    base["consecutiveFailures"] = payload.get("consecutive_failures", 0)
    base["restartCount"] = payload.get("restart_count", 0)
    base["lastRestartReason"] = payload.get("last_restart_reason")
    base["lastIncidentId"] = payload.get("last_incident_id")
    base["updatedAt"] = payload.get("updated_at")
    base["currentCaptureId"] = payload.get("current_capture_id")
    base["currentChunkStartedAt"] = payload.get("current_chunk_started_at")
    base["currentSnapshotRefreshCount"] = payload.get("current_snapshot_refresh_count", 0)
    base["currentReconnectCount"] = payload.get("current_reconnect_count", 0)
    base["lastSuccess"] = payload.get("last_success")
    base["lastError"] = payload.get("last_error")
    live_observation = payload.get("live_observation")
    if isinstance(live_observation, dict):
        base["liveObservation"] = live_observation

    updated_at = parse_iso(base["updatedAt"])
    if updated_at is not None:
        base["secondsSinceUpdate"] = max(0, int((datetime.now(UTC) - updated_at).total_seconds()))

    last_success = payload.get("last_success")
    if isinstance(last_success, dict):
        session_path = last_success.get("capture_session_path")
        if isinstance(session_path, str) and session_path:
            session_result = remote_cat(session_path)
            if session_result["ok"] and session_result["stdout"].strip():
                try:
                    base["lastSuccessSession"] = json.loads(session_result["stdout"])
                except json.JSONDecodeError:
                    base["lastSuccessSession"] = None
    quality_path = payload.get("last_quality_path")
    if isinstance(quality_path, str) and quality_path:
        quality_result = remote_cat(quality_path)
        if quality_result["ok"] and quality_result["stdout"].strip():
            try:
                base["lastQuality"] = json.loads(quality_result["stdout"])
            except json.JSONDecodeError:
                base["lastQuality"] = None

    chunk_seconds = base["chunkSeconds"] or 0
    sleep_seconds = base["sleepSeconds"] or 0
    stale_limit = chunk_seconds + sleep_seconds + 90
    error_capture_id = None
    error_recorded_at = None
    if isinstance(base["lastError"], dict):
        error_capture_id = base["lastError"].get("capture_id")
        error_recorded_at = parse_iso(base["lastError"].get("recorded_at"))

    current_capture_id = base["currentCaptureId"]
    active_error = _is_same_capture(current_capture_id, error_capture_id)

    updated_at = parse_iso(base["updatedAt"])
    if active_error and error_recorded_at and updated_at:
        active_error = error_recorded_at >= updated_at

    health = "healthy"
    if active_error:
        health = "error"
    elif base["qualityState"] == "attention_required":
        health = "error"
    elif base["qualityState"] in {"degraded", "error"}:
        health = "warning" if base["qualityState"] == "degraded" else "error"
    elif base["process"] != "running":
        health = "warning"
    elif base["state"] not in {"running", "sleeping", "complete"}:
        health = "warning"
    elif base["secondsSinceUpdate"] is not None and stale_limit > 0 and base["secondsSinceUpdate"] > stale_limit:
        health = "warning"
    elif base["lastError"]:
        base["recoveredFromError"] = True
    base["health"] = health
    return base


def build_paper_status() -> dict[str, Any]:
    result = command_result([str(TRADE_CMD), "paper-status"], timeout=20)
    payload: dict[str, Any] = {
        "ok": result["ok"],
        "commandError": None if result["ok"] else (result["stderr"] or result["stdout"]).strip(),
        "sessionId": None,
        "process": "unknown",
        "state": "idle",
        "updatedAt": None,
        "symbol": None,
    }
    if not result["ok"]:
        return payload
    metadata, data = parse_prefixed_json(result["stdout"])
    if metadata.get("state") == "idle":
        payload["process"] = "stopped"
        return payload
    payload["sessionId"] = metadata.get("session")
    payload["process"] = metadata.get("process", "unknown")
    if isinstance(data, dict):
        payload["state"] = data.get("state", payload["state"])
        payload["updatedAt"] = data.get("updatedAt")
        payload["symbol"] = data.get("symbol")
    return payload


def build_system_overview() -> dict[str, Any]:
    tunnel = command_result(["systemctl", "--user", "is-active", TUNNEL_SERVICE], timeout=10)
    dev_ip = command_result([str(DEV_CMD), "ip"], timeout=20)
    trade_ip = command_result([str(TRADE_CMD), "ip"], timeout=20)
    return {
        "timestamp": now_iso(),
        "dashboardUrl": DASHBOARD_URL,
        "tunnel": {
            "active": tunnel["ok"] and tunnel["stdout"].strip() == "active",
            "state": tunnel["stdout"].strip() if tunnel["stdout"].strip() else "unknown",
            "error": None if tunnel["ok"] else (tunnel["stderr"] or tunnel["stdout"]).strip(),
        },
        "devVm": {
            "ip": dev_ip["stdout"].strip() if dev_ip["ok"] else None,
            "error": None if dev_ip["ok"] else (dev_ip["stderr"] or dev_ip["stdout"]).strip(),
        },
        "tradeVm": {
            "ip": trade_ip["stdout"].strip() if trade_ip["ok"] else None,
            "error": None if trade_ip["ok"] else (trade_ip["stderr"] or trade_ip["stdout"]).strip(),
        },
    }


def audit_symbol_map(audit_report: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    if not isinstance(audit_report, dict):
        return {}
    rows = audit_report.get("symbols")
    if not isinstance(rows, list):
        return {}
    result: dict[str, dict[str, Any]] = {}
    for item in rows:
        if isinstance(item, dict) and isinstance(item.get("symbol"), str):
            result[str(item["symbol"])] = item
    return result


def latest_fault_by_symbol(
    rows: list[dict[str, Any]],
    acknowledged_incidents: set[str],
) -> dict[str, dict[str, Any]]:
    latest: dict[str, dict[str, Any]] = {}
    for item in rows:
        symbol = item.get("symbol")
        incident_id = item.get("incident_id")
        if not isinstance(symbol, str):
            continue
        payload = dict(item)
        payload["acknowledged"] = isinstance(incident_id, str) and incident_id in acknowledged_incidents
        latest[symbol] = payload
    return latest


def collect_board_state() -> dict[str, Any]:
    system = build_system_overview()
    paper = build_paper_status()
    watchlist = load_watchlist()
    audit_report = load_latest_audit()
    acknowledged_incidents = load_acknowledged_incidents()
    audit_symbols = audit_symbol_map(audit_report)
    active_faults = latest_fault_by_symbol(
        audit_report.get("active_faults", []) if isinstance(audit_report, dict) else [],
        acknowledged_incidents,
    )
    recovered_faults = latest_fault_by_symbol(
        audit_report.get("recovered_faults", []) if isinstance(audit_report, dict) else [],
        acknowledged_incidents,
    )
    recorders = [
        build_recorder(item["symbol"], configured_chunk_seconds=item.get("chunkSeconds"))
        for item in watchlist
    ]

    alerts: list[dict[str, str]] = []
    if not system["tunnel"]["active"]:
        alerts.append({"level": "warning", "message": "OpenClaw dev tunnel is not active."})
    if system["tradeVm"]["error"]:
        alerts.append({"level": "error", "message": f"Trade VM not reachable: {system['tradeVm']['error']}"})
    for recorder in recorders:
        _annotate_price_change(recorder)
        audit_entry = audit_symbols.get(recorder["symbol"], {})
        recorder["discontinuitySeconds"] = audit_entry.get("discontinuity_seconds", 0.0)
        recorder["chunkSuccessRatePercent"] = audit_entry.get("chunk_success_rate_percent")
        recorder["latestGoodCompletedAt"] = audit_entry.get("latest_good_completed_at")
        recorder["ageOfLastGoodChunkSeconds"] = None
        latest_good_at = parse_iso(recorder["latestGoodCompletedAt"])
        if latest_good_at is not None:
            recorder["ageOfLastGoodChunkSeconds"] = max(
                0, int((datetime.now(UTC) - latest_good_at).total_seconds())
            )
        recorder["latestDepthUsable"] = audit_entry.get("latest_depth_usable")
        recorder["latestIncident"] = active_faults.get(recorder["symbol"]) or recovered_faults.get(recorder["symbol"])
        if recorder["commandError"]:
            alerts.append({"level": "error", "message": f"{recorder['symbol']}: {recorder['commandError']}"})
            continue
        latest_incident = recorder["latestIncident"]
        incident_acknowledged = isinstance(latest_incident, dict) and latest_incident.get("acknowledged") is True
        if recorder["health"] == "error" and not incident_acknowledged:
            alerts.append({"level": "error", "message": f"{recorder['symbol']} recorder reported an error."})
        elif recorder["health"] == "warning" and not incident_acknowledged:
            alerts.append({"level": "warning", "message": f"{recorder['symbol']} recorder needs attention."})
    if not paper["ok"]:
        alerts.append({"level": "warning", "message": "Paper status check failed."})

    return {
        "system": system,
        "watchlist": watchlist,
        "recorders": recorders,
        "paper": paper,
        "alerts": alerts,
        "audit": {
            "path": str(AUDIT_PATH),
            "generatedAt": audit_report.get("audit_generated_at") if isinstance(audit_report, dict) else None,
            "discontinuities": len(audit_report.get("discontinuities", [])) if isinstance(audit_report, dict) else 0,
            "activeFaults": len(audit_report.get("active_faults", [])) if isinstance(audit_report, dict) else 0,
        },
        "commands": {
            "openClawDashboard": DASHBOARD_URL,
            "tradeShell": "codex-trade-runtime ssh",
            "phase3Verify": "codex-trade-runtime phase3-verify",
            "stackFull": "codex-stack-check full",
            "auditMarkdown": "/capture-audit/latest.md",
            "auditJson": "/capture-audit/latest.json",
            "incidentSummary": "/api/incidents/summary",
        },
    }


def run_sampler() -> None:
    while not SAMPLER_STOP.is_set():
        try:
            collect_board_state()
        except Exception:
            pass
        SAMPLER_STOP.wait(SAMPLER_INTERVAL_SECONDS)


def read_request_body(handler: SimpleHTTPRequestHandler) -> dict[str, Any]:
    length = int(handler.headers.get("Content-Length", "0"))
    if length <= 0:
        return {}
    raw = handler.rfile.read(length)
    if not raw:
        return {}
    return json.loads(raw.decode("utf-8"))


def action_response(action: str, symbol: str, *, chunk_seconds: int | None = None) -> dict[str, Any]:
    if action == "start":
        args = [str(TRADE_CMD), "recorder-start", symbol]
        if chunk_seconds is not None:
            args.append(str(chunk_seconds))
    elif action == "stop":
        args = [str(TRADE_CMD), "recorder-stop", symbol, "operator_stop_from_board"]
    elif action == "restart":
        stop_result = command_result([str(TRADE_CMD), "recorder-stop", symbol, "operator_restart_from_board"], timeout=20)
        args = [str(TRADE_CMD), "recorder-start", symbol, str(chunk_seconds or 300)]
        start_result = command_result(args, timeout=20)
        return {
            "ok": stop_result["ok"] and start_result["ok"],
            "message": "recorder restarted" if start_result["ok"] else "recorder restart failed",
            "stop": stop_result,
            "start": start_result,
        }
    else:
        raise ValueError(f"unsupported action: {action}")

    result = command_result(args, timeout=20)
    if result["ok"] and action == "start":
        upsert_watch_symbol(symbol, normalize_chunk_seconds(chunk_seconds, default=300))
    return {
        "ok": result["ok"],
        "message": result["stdout"].strip() if result["stdout"].strip() else (result["stderr"] or "").strip(),
        "result": result,
    }


class MonitorHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=str(STATIC_ROOT), **kwargs)

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def respond_json(self, payload: dict[str, Any], *, status: HTTPStatus = HTTPStatus.OK) -> None:
        encoded = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/status":
            self.respond_json(collect_board_state())
            return
        if parsed.path == "/api/incidents":
            raw_symbol = parse_qs(parsed.query).get("symbol", [""])[0]
            symbol = None
            if raw_symbol:
                try:
                    symbol = normalize_symbol(raw_symbol)
                except ValueError:
                    self.respond_json({"ok": False, "message": "unsupported symbol"}, status=HTTPStatus.BAD_REQUEST)
                    return
            result = command_result([str(TRADE_CMD), "incident-tail", *( [symbol] if symbol else [] )], timeout=20)
            payload = []
            if result["ok"] and result["stdout"].strip():
                try:
                    payload = json.loads(result["stdout"])
                except json.JSONDecodeError:
                    payload = []
            acknowledged = load_acknowledged_incidents()
            for item in payload:
                if isinstance(item, dict) and isinstance(item.get("incident_id"), str):
                    item["acknowledged"] = item["incident_id"] in acknowledged
            self.respond_json({"ok": result["ok"], "rows": payload, "error": None if result["ok"] else (result["stderr"] or result["stdout"]).strip()})
            return
        if parsed.path == "/api/gaps":
            raw_symbol = parse_qs(parsed.query).get("symbol", [""])[0]
            symbol = None
            if raw_symbol:
                try:
                    symbol = normalize_symbol(raw_symbol)
                except ValueError:
                    self.respond_json({"ok": False, "message": "unsupported symbol"}, status=HTTPStatus.BAD_REQUEST)
                    return
            result = command_result([str(TRADE_CMD), "gap-tail", *( [symbol] if symbol else [] )], timeout=20)
            payload = []
            if result["ok"] and result["stdout"].strip():
                try:
                    payload = json.loads(result["stdout"])
                except json.JSONDecodeError:
                    payload = []
            self.respond_json({"ok": result["ok"], "rows": payload, "error": None if result["ok"] else (result["stderr"] or result["stdout"]).strip()})
            return
        if parsed.path == "/api/incidents/summary":
            result = remote_cat(f"{TRADE_REPO_ROOT}/services/binance-live-capture/incidents/latest.md")
            self.respond_json(
                {
                    "ok": result["ok"],
                    "markdown": result["stdout"],
                    "error": None if result["ok"] else (result["stderr"] or result["stdout"]).strip(),
                }
            )
            return
        if parsed.path == "/api/logs":
            raw_symbol = parse_qs(parsed.query).get("symbol", [""])[0]
            try:
                symbol = normalize_symbol(raw_symbol)
            except ValueError:
                self.respond_json({"ok": False, "message": "unsupported symbol"}, status=HTTPStatus.BAD_REQUEST)
                return
            symbol_lower = symbol.lower()
            log_path = f"{TRADE_REPO_ROOT}/services/binance-live-capture/runtime/recorder-{symbol_lower}.log"
            result = remote_tail(log_path, lines=40)
            self.respond_json(
                {
                    "ok": result["ok"],
                    "symbol": symbol,
                    "logPath": log_path,
                    "lines": result["stdout"].splitlines(),
                    "error": None if result["ok"] else (result["stderr"] or result["stdout"]).strip(),
                }
            )
            return

        if parsed.path in {"/", ""}:
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path not in {
            "/api/recorder/start",
            "/api/recorder/stop",
            "/api/recorder/restart",
            "/api/watchlist/add",
            "/api/watchlist/remove",
            "/api/incident/ack",
        }:
            self.respond_json({"ok": False, "message": "unknown endpoint"}, status=HTTPStatus.NOT_FOUND)
            return

        try:
            payload = read_request_body(self)
        except json.JSONDecodeError:
            self.respond_json({"ok": False, "message": "invalid JSON body"}, status=HTTPStatus.BAD_REQUEST)
            return

        action = parsed.path.rsplit("/", 1)[-1]
        if parsed.path == "/api/incident/ack":
            incident_id = str(payload.get("incidentId", "")).strip()
            if not incident_id:
                self.respond_json({"ok": False, "message": "incidentId is required"}, status=HTTPStatus.BAD_REQUEST)
                return
            acknowledged = load_acknowledged_incidents()
            acknowledged.add(incident_id)
            save_acknowledged_incidents(acknowledged)
            self.respond_json({"ok": True, "incidentId": incident_id, "board": collect_board_state()})
            return

        raw_symbol = str(payload.get("symbol", ""))
        try:
            symbol = normalize_symbol(raw_symbol)
        except ValueError as exc:
            self.respond_json({"ok": False, "message": str(exc)}, status=HTTPStatus.BAD_REQUEST)
            return

        try:
            chunk_seconds = normalize_chunk_seconds(payload.get("chunkSeconds"), default=300)
        except ValueError as exc:
            self.respond_json({"ok": False, "message": str(exc)}, status=HTTPStatus.BAD_REQUEST)
            return

        if parsed.path == "/api/watchlist/add":
            watchlist = upsert_watch_symbol(symbol, chunk_seconds)
            start_recorder = bool(payload.get("startRecorder", True))
            action_result: dict[str, Any] = {
                "ok": True,
                "message": "watchlist updated",
                "watchlist": watchlist,
            }
            if start_recorder:
                action_result = action_response("start", symbol, chunk_seconds=chunk_seconds)
            self.respond_json(
                {
                    "action": "watchlist-add",
                    "symbol": symbol,
                    "result": action_result,
                    "board": collect_board_state(),
                },
                status=HTTPStatus.OK if action_result["ok"] else HTTPStatus.BAD_GATEWAY,
            )
            return
        if parsed.path == "/api/watchlist/remove":
            watchlist = remove_watch_symbol(symbol)
            self.respond_json(
                {
                    "action": "watchlist-remove",
                    "symbol": symbol,
                    "result": {
                        "ok": True,
                        "message": "symbol removed from board watchlist; recorder left untouched",
                        "watchlist": watchlist,
                    },
                    "board": collect_board_state(),
                }
            )
            return
        result = action_response(action, symbol, chunk_seconds=chunk_seconds)
        status = HTTPStatus.OK if result["ok"] else HTTPStatus.BAD_GATEWAY
        response = {
            "action": action,
            "symbol": symbol,
            "result": result,
            "board": collect_board_state(),
        }
        self.respond_json(response, status=status)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="codex-monitor-board")
    subparsers = parser.add_subparsers(dest="command", required=True)

    serve = subparsers.add_parser("serve", help="run the host-local monitor board")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=19080)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the public-safe monitor-board backend example."""
    parser = build_parser()
    args = parser.parse_args(argv)
    SAMPLER_STOP.clear()
    sampler = threading.Thread(target=run_sampler, name="codex-monitor-board-sampler", daemon=True)
    sampler.start()
    server = ThreadingHTTPServer((args.host, args.port), MonitorHandler)
    print(f"[monitor-board] serving on http://{args.host}:{args.port}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        SAMPLER_STOP.set()
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
