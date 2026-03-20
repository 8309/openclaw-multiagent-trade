from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path
import re
import shutil


RUN_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]*$")
RUN_ROOT_PREFIX = Path("services/backtest-runner/runs")
DATASET_MANIFEST_ID = "binance-historical-dataset-manifest/v1"
BACKTEST_REPORT_ID = "trade-driven-backtest-report/v1"
ORDER_LOG_ID = "paper-order-log/v1"
FILL_LOG_ID = "paper-fill-log/v1"
PNL_REPORT_ID = "paper-pnl-report/v1"
RECON_REPORT_ID = "paper-reconciliation-report/v1"


def default_repo_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _read_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _validate_relative_path(relative_path: str) -> None:
    candidate = Path(relative_path)
    if candidate.is_absolute() or ".." in candidate.parts or "://" in relative_path:
        raise ValueError(f"unsafe manifest path: {relative_path}")


def _resolve_repo_path(repo_root: Path, relative_path: str, *, must_exist: bool, label: str) -> Path:
    _validate_relative_path(relative_path)
    candidate = (repo_root / relative_path).resolve(strict=False)
    if not candidate.is_relative_to(repo_root.resolve()):
        raise ValueError(f"unsafe manifest path: {relative_path}")
    if must_exist and not candidate.exists():
        raise ValueError(f"{label} does not exist: {relative_path}")
    return candidate


def _resolve_contract(repo_root: Path, catalog_rel: str, contract_id: str) -> dict[str, object]:
    catalog_path = _resolve_repo_path(repo_root, catalog_rel, must_exist=True, label="contract catalog")
    catalog = _read_json(catalog_path)
    contracts = catalog.get("contracts")
    if not isinstance(contracts, dict) or contract_id not in contracts or not isinstance(contracts[contract_id], dict):
        raise ValueError(f"contract id not found in catalog: {contract_id}")
    contract_path_rel = contracts[contract_id].get("path")
    if not isinstance(contract_path_rel, str):
        raise ValueError(f"catalog entry missing path for {contract_id}")
    contract_path = _resolve_repo_path(repo_root, contract_path_rel, must_exist=True, label="contract file")
    contract = _read_json(contract_path)
    if contract.get("contract_id") != contract_id:
        raise ValueError(f"contract file id does not match requested binding: {contract_id}")
    return contract


def _prepare_run_root(run_root: Path, *, replace: bool) -> None:
    if run_root.exists():
        if not run_root.is_dir():
            raise ValueError(f"run root already exists and is not a directory: {run_root}")
        if any(run_root.iterdir()):
            if not replace:
                raise ValueError(
                    f"run root already exists and is not empty: {run_root}; pass --replace to overwrite"
                )
            shutil.rmtree(run_root)
    run_root.mkdir(parents=True, exist_ok=True)


def run_backtest(*, repo_root: Path, manifest_path: Path, replace: bool) -> dict[str, object]:
    manifest = _read_json(manifest_path)
    run_id = manifest.get("run_id")
    if not isinstance(run_id, str) or not RUN_ID_PATTERN.fullmatch(run_id):
        raise ValueError("manifest run_id must be lowercase kebab-case")

    contracts = manifest.get("contracts")
    if not isinstance(contracts, dict):
        raise ValueError("manifest must contain a contracts object")

    dataset_manifest_path_rel = manifest.get("dataset_manifest_path")
    if not isinstance(dataset_manifest_path_rel, str) or not dataset_manifest_path_rel:
        raise ValueError("manifest dataset_manifest_path must be a non-empty string")
    dataset_manifest_path = _resolve_repo_path(
        repo_root, dataset_manifest_path_rel, must_exist=True, label="dataset manifest"
    )
    dataset_manifest = _read_json(dataset_manifest_path)
    if dataset_manifest.get("contractId") != DATASET_MANIFEST_ID:
        raise ValueError("dataset manifest contractId must be binance-historical-dataset-manifest/v1")

    data_catalog_rel = contracts.get("data_catalog")
    research_catalog_rel = contracts.get("research_catalog")
    execution_catalog_rel = contracts.get("execution_catalog")
    if not all(isinstance(value, str) and value for value in (data_catalog_rel, research_catalog_rel, execution_catalog_rel)):
        raise ValueError("manifest contract catalogs must be non-empty strings")

    required_contracts = {
        "dataset_manifest": DATASET_MANIFEST_ID,
        "market_data": "perp-event-stream/v1",
        "backtest_report": BACKTEST_REPORT_ID,
        "paper_order_log": ORDER_LOG_ID,
        "paper_fill_log": FILL_LOG_ID,
        "paper_pnl_report": PNL_REPORT_ID,
        "paper_reconciliation_report": RECON_REPORT_ID,
    }
    for field_name, expected_id in required_contracts.items():
        actual = contracts.get(field_name)
        if actual != expected_id:
            raise ValueError(f"manifest contracts.{field_name} must be {expected_id}")

    _resolve_contract(repo_root, data_catalog_rel, DATASET_MANIFEST_ID)
    _resolve_contract(repo_root, data_catalog_rel, "perp-event-stream/v1")
    _resolve_contract(repo_root, research_catalog_rel, BACKTEST_REPORT_ID)
    _resolve_contract(repo_root, execution_catalog_rel, ORDER_LOG_ID)
    _resolve_contract(repo_root, execution_catalog_rel, FILL_LOG_ID)
    _resolve_contract(repo_root, execution_catalog_rel, PNL_REPORT_ID)
    _resolve_contract(repo_root, execution_catalog_rel, RECON_REPORT_ID)

    strategy = manifest.get("strategy")
    if not isinstance(strategy, dict):
        raise ValueError("manifest strategy must be an object")
    required_strategy_fields = (
        "strategy_id",
        "symbol",
        "side",
        "quantity",
        "entry_trade_index",
        "exit_trade_index",
        "fee_bps",
        "funding_bps",
    )
    for field_name in required_strategy_fields:
        if field_name not in strategy:
            raise ValueError(f"manifest strategy missing required field: {field_name}")

    symbol = strategy["symbol"]
    if not isinstance(symbol, str) or symbol != dataset_manifest.get("symbol"):
        raise ValueError("manifest strategy.symbol must match the dataset manifest symbol")
    side = strategy["side"]
    if side not in {"buy", "sell"}:
        raise ValueError("manifest strategy.side must be buy or sell")
    quantity = strategy["quantity"]
    if not isinstance(quantity, (int, float)) or isinstance(quantity, bool) or quantity <= 0:
        raise ValueError("manifest strategy.quantity must be a positive number")
    entry_index = strategy["entry_trade_index"]
    exit_index = strategy["exit_trade_index"]
    if not isinstance(entry_index, int) or not isinstance(exit_index, int) or entry_index < 0 or exit_index <= entry_index:
        raise ValueError("manifest strategy entry/exit indices must be integers with exit > entry >= 0")
    fee_bps = strategy["fee_bps"]
    funding_bps = strategy["funding_bps"]
    if not isinstance(fee_bps, (int, float)) or not isinstance(funding_bps, (int, float)):
        raise ValueError("manifest strategy fee_bps and funding_bps must be numeric")

    outputs = manifest.get("outputs")
    if not isinstance(outputs, dict) or not isinstance(outputs.get("run_root"), str):
        raise ValueError("manifest outputs.run_root must be a non-empty string")
    run_root_rel = outputs["run_root"]
    if not run_root_rel.startswith(str(RUN_ROOT_PREFIX) + "/"):
        raise ValueError(f"manifest outputs.run_root must stay under {RUN_ROOT_PREFIX}/")
    run_root = _resolve_repo_path(repo_root, run_root_rel, must_exist=False, label="run root")
    _prepare_run_root(run_root, replace=replace)

    normalized_events_path_rel = dataset_manifest.get("normalized_events_path")
    if not isinstance(normalized_events_path_rel, str) or not normalized_events_path_rel:
        raise ValueError("dataset manifest missing normalized_events_path")
    normalized_events_path = _resolve_repo_path(
        repo_root, normalized_events_path_rel, must_exist=True, label="normalized events"
    )
    if dataset_manifest.get("normalized_events_contract") != "perp-event-stream/v1":
        raise ValueError("dataset manifest normalized_events_contract must be perp-event-stream/v1")

    trade_events: list[dict[str, object]] = []
    for raw_line in normalized_events_path.read_text(encoding="utf-8").splitlines():
        if not raw_line.strip():
            continue
        event = json.loads(raw_line)
        if event.get("event") == "trade":
            trade_events.append(event)
    if exit_index >= len(trade_events):
        raise ValueError("historical dataset does not contain enough trades for the requested strategy")

    entry_event = trade_events[entry_index]
    exit_event = trade_events[exit_index]
    entry_price = float(entry_event["price"])
    exit_price = float(exit_event["price"])
    direction = 1.0 if side == "buy" else -1.0
    gross_pnl = (exit_price - entry_price) * float(quantity) * direction
    fee_paid = (entry_price + exit_price) * float(quantity) * float(fee_bps) / 10000
    funding_paid = exit_price * float(quantity) * float(funding_bps) / 10000
    net_pnl = gross_pnl - fee_paid - funding_paid

    order_log = {
        "contractId": ORDER_LOG_ID,
        "session_id": run_id,
        "orders": [
            {"order_id": f"{run_id}-entry", "side": side, "quantity": quantity, "kind": "market-entry"},
            {"order_id": f"{run_id}-exit", "side": "sell" if side == "buy" else "buy", "quantity": quantity, "kind": "market-exit"},
        ],
    }
    fill_log = {
        "contractId": FILL_LOG_ID,
        "session_id": run_id,
        "fills": [
            {"order_id": f"{run_id}-entry", "price": entry_price, "quantity": quantity, "ts": entry_event["ts"]},
            {"order_id": f"{run_id}-exit", "price": exit_price, "quantity": quantity, "ts": exit_event["ts"]},
        ],
    }
    pnl_report = {
        "contractId": PNL_REPORT_ID,
        "session_id": run_id,
        "realized_pnl": gross_pnl,
        "fee_paid": fee_paid + funding_paid,
        "net_pnl": net_pnl,
    }
    reconciliation = {
        "contractId": RECON_REPORT_ID,
        "session_id": run_id,
        "status": "balanced",
        "open_position": 0,
        "order_count": 2,
        "fill_count": 2,
    }
    report = {
        "contractId": BACKTEST_REPORT_ID,
        "run_id": run_id,
        "status": "complete",
        "symbol": symbol,
        "dataset_manifest_path": dataset_manifest_path_rel,
        "mode_label": "trade-driven historical backtest",
        "metrics": {
            "trade_count": len(trade_events),
            "entry_price": entry_price,
            "exit_price": exit_price,
            "gross_pnl": gross_pnl,
            "fee_paid": fee_paid + funding_paid,
            "net_pnl": net_pnl,
        },
    }

    plan = {
        "runId": run_id,
        "strategy": strategy,
        "datasetManifestPath": dataset_manifest_path_rel,
        "runRoot": str(run_root),
        "createdAt": datetime.now(UTC).isoformat(),
    }
    status = {
        "runId": run_id,
        "state": "complete",
        "mode": "historical",
        "modeLabel": "trade-driven historical backtest",
        "updatedAt": datetime.now(UTC).isoformat(),
    }

    plan_path = run_root / "plan.json"
    status_path = run_root / "status.json"
    report_path = run_root / "backtest-report.json"
    order_log_path = run_root / "paper-order-log.json"
    fill_log_path = run_root / "paper-fill-log.json"
    pnl_report_path = run_root / "paper-pnl-report.json"
    reconciliation_path = run_root / "paper-reconciliation-report.json"
    _write_json(plan_path, plan)
    _write_json(status_path, status)
    _write_json(report_path, report)
    _write_json(order_log_path, order_log)
    _write_json(fill_log_path, fill_log)
    _write_json(pnl_report_path, pnl_report)
    _write_json(reconciliation_path, reconciliation)

    return {
        "ok": True,
        "runRoot": str(run_root),
        "planPath": str(plan_path),
        "statusPath": str(status_path),
        "backtestReportPath": str(report_path),
        "paperOrderLogPath": str(order_log_path),
        "paperFillLogPath": str(fill_log_path),
        "paperPnlReportPath": str(pnl_report_path),
        "paperReconciliationReportPath": str(reconciliation_path),
    }
