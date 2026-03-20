from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path
import shutil
import subprocess


ORDER_LOG_ID = "paper-order-log/v1"
FILL_LOG_ID = "paper-fill-log/v1"
PNL_REPORT_ID = "paper-pnl-report/v1"
RECON_REPORT_ID = "paper-reconciliation-report/v1"
CAPTURE_SESSION_ID = "binance-live-capture-session/v1"


def default_repo_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _read_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _sessions_root(repo_root: Path) -> Path:
    return repo_root / "services" / "local-paper-engine" / "sessions"


def _prepare_session_root(session_root: Path, *, replace: bool) -> None:
    if session_root.exists():
        if not session_root.is_dir():
            raise ValueError(f"session root already exists and is not a directory: {session_root}")
        if any(session_root.iterdir()):
            if not replace:
                raise ValueError(
                    f"session root already exists and is not empty: {session_root}; pass --replace to overwrite"
                )
            shutil.rmtree(session_root)
    session_root.mkdir(parents=True, exist_ok=True)


def _reject_credentials() -> None:
    for env_name in ("BINANCE_API_KEY", "BINANCE_API_SECRET", "BINANCE_KEY", "BINANCE_SECRET"):
        if env_name in __import__("os").environ:
            raise ValueError("local-paper mode must not run with exchange credentials configured")


def _load_capture_session(repo_root: Path, capture_ref: Path) -> tuple[dict[str, object], Path]:
    capture_path = capture_ref
    if capture_path.is_dir():
        capture_path = capture_path / "capture-session.json"
    if not capture_path.is_file():
        raise ValueError(f"capture session does not exist: {capture_ref}")
    session = _read_json(capture_path)
    if session.get("contractId") != CAPTURE_SESSION_ID:
        raise ValueError("capture session contractId must be binance-live-capture-session/v1")
    if session.get("sequence_status") != "ok":
        raise ValueError("capture session sequence_status must be ok")
    normalized_rel = session.get("normalized_events_path")
    if not isinstance(normalized_rel, str) or not normalized_rel:
        raise ValueError("capture session missing normalized_events_path")
    normalized_path = (repo_root / normalized_rel).resolve()
    if not normalized_path.is_file():
        raise ValueError("capture session normalized events file does not exist")
    return session, normalized_path


def _load_strategy(path: Path) -> dict[str, object]:
    strategy = _read_json(path)
    required = (
        "strategy_id",
        "symbol",
        "side",
        "quantity",
        "entry_trade_count",
        "exit_trade_count",
        "fee_bps",
    )
    for field_name in required:
        if field_name not in strategy:
            raise ValueError(f"strategy missing required field: {field_name}")
    if strategy["side"] not in {"buy", "sell"}:
        raise ValueError("strategy side must be buy or sell")
    if strategy["exit_trade_count"] <= strategy["entry_trade_count"]:
        raise ValueError("strategy exit_trade_count must be greater than entry_trade_count")
    return strategy


def run_paper_session(
    *,
    repo_root: Path,
    strategy_path: Path,
    capture_ref: Path,
    session_id: str,
    replace: bool,
) -> dict[str, object]:
    _reject_credentials()
    repo_root = repo_root.resolve()
    strategy = _load_strategy(strategy_path)
    capture_session, normalized_events_path = _load_capture_session(repo_root, capture_ref)
    if capture_session.get("symbol") != strategy.get("symbol"):
        raise ValueError("strategy symbol must match capture session symbol")

    session_root = _sessions_root(repo_root) / session_id
    _prepare_session_root(session_root, replace=replace)

    last_bid: float | None = None
    last_ask: float | None = None
    trade_count = 0
    entry_fill: dict[str, object] | None = None
    exit_fill: dict[str, object] | None = None

    for raw_line in normalized_events_path.read_text(encoding="utf-8").splitlines():
        if not raw_line.strip():
            continue
        event = json.loads(raw_line)
        if event.get("event") == "book_snapshot":
            last_bid = float(event["bid"])
            last_ask = float(event["ask"])
            continue
        if event.get("event") != "trade":
            continue

        trade_count += 1
        if entry_fill is None and trade_count >= int(strategy["entry_trade_count"]):
            if last_bid is None or last_ask is None:
                raise ValueError("local paper engine requires a book snapshot before entry")
            entry_fill = {
                "order_id": f"{session_id}-entry",
                "price": last_ask if strategy["side"] == "buy" else last_bid,
                "quantity": float(strategy["quantity"]),
                "ts": event["ts"],
            }
            continue

        if entry_fill is not None and exit_fill is None and trade_count >= int(strategy["exit_trade_count"]):
            if last_bid is None or last_ask is None:
                raise ValueError("local paper engine requires a book snapshot before exit")
            exit_fill = {
                "order_id": f"{session_id}-exit",
                "price": last_bid if strategy["side"] == "buy" else last_ask,
                "quantity": float(strategy["quantity"]),
                "ts": event["ts"],
            }
            break

    if entry_fill is None or exit_fill is None:
        raise ValueError("local paper engine did not observe enough events to complete the session")

    direction = 1.0 if strategy["side"] == "buy" else -1.0
    quantity = float(strategy["quantity"])
    entry_price = float(entry_fill["price"])
    exit_price = float(exit_fill["price"])
    gross_pnl = (exit_price - entry_price) * quantity * direction
    fee_paid = (entry_price + exit_price) * quantity * float(strategy["fee_bps"]) / 10000
    net_pnl = gross_pnl - fee_paid

    order_log = {
        "contractId": ORDER_LOG_ID,
        "session_id": session_id,
        "orders": [
            {"order_id": entry_fill["order_id"], "kind": "market-entry", "side": strategy["side"], "quantity": quantity},
            {
                "order_id": exit_fill["order_id"],
                "kind": "market-exit",
                "side": "sell" if strategy["side"] == "buy" else "buy",
                "quantity": quantity,
            },
        ],
    }
    fill_log = {
        "contractId": FILL_LOG_ID,
        "session_id": session_id,
        "fills": [entry_fill, exit_fill],
    }
    pnl_report = {
        "contractId": PNL_REPORT_ID,
        "session_id": session_id,
        "realized_pnl": gross_pnl,
        "fee_paid": fee_paid,
        "net_pnl": net_pnl,
    }
    reconciliation = {
        "contractId": RECON_REPORT_ID,
        "session_id": session_id,
        "status": "balanced",
        "open_position": 0,
        "order_count": 2,
        "fill_count": 2,
    }
    status = {
        "sessionId": session_id,
        "state": "complete",
        "symbol": strategy["symbol"],
        "updatedAt": datetime.now(UTC).isoformat(),
    }

    status_path = session_root / "status.json"
    order_log_path = session_root / "paper-order-log.json"
    fill_log_path = session_root / "paper-fill-log.json"
    pnl_report_path = session_root / "paper-pnl-report.json"
    reconciliation_path = session_root / "paper-reconciliation-report.json"
    _write_json(status_path, status)
    _write_json(order_log_path, order_log)
    _write_json(fill_log_path, fill_log)
    _write_json(pnl_report_path, pnl_report)
    _write_json(reconciliation_path, reconciliation)

    return {
        "ok": True,
        "sessionRoot": str(session_root),
        "statusPath": str(status_path),
        "paperOrderLogPath": str(order_log_path),
        "paperFillLogPath": str(fill_log_path),
        "paperPnlReportPath": str(pnl_report_path),
        "paperReconciliationReportPath": str(reconciliation_path),
    }


def run_live_session(
    *,
    repo_root: Path,
    strategy_path: Path,
    session_id: str,
    seconds: int,
    replace: bool,
) -> dict[str, object]:
    strategy = _load_strategy(strategy_path)
    capture_service = repo_root / "services" / "binance-live-capture" / "run.sh"
    capture_id = f"{session_id}-capture"
    completed = subprocess.run(
        [
            str(capture_service),
            "capture-live",
            str(strategy["symbol"]),
            "--capture-id",
            capture_id,
            "--seconds",
            str(seconds),
            "--repo-root",
            str(repo_root),
            "--replace",
            "--json",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise ValueError(f"binance-live-capture failed: {detail}")
    capture_result = json.loads(completed.stdout)
    return run_paper_session(
        repo_root=repo_root,
        strategy_path=strategy_path,
        capture_ref=Path(capture_result["captureSessionPath"]),
        session_id=session_id,
        replace=replace,
    )
