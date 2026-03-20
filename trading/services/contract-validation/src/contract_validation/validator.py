from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path


REQUIRED_PATHS = (
    "packages/data-contracts",
    "packages/data-contracts/catalog.json",
    "packages/data-contracts/contracts/perp-event-stream.v1.json",
    "packages/data-contracts/contracts/offline-replay-manifest.v1.json",
    "packages/data-contracts/contracts/binance-historical-dataset-manifest.v1.json",
    "packages/data-contracts/contracts/binance-live-capture-session.v1.json",
    "packages/research-contracts",
    "packages/research-contracts/catalog.json",
    "packages/research-contracts/contracts/offline-research-run.v1.json",
    "packages/research-contracts/contracts/evaluation-report.v1.json",
    "packages/research-contracts/contracts/trade-driven-backtest-report.v1.json",
    "packages/risk-policy-contracts",
    "packages/risk-policy-contracts/catalog.json",
    "packages/risk-policy-contracts/contracts/risk-envelope.v1.json",
    "packages/risk-policy-contracts/contracts/risk-check-result.v1.json",
    "packages/deterministic-execution-contracts",
    "packages/deterministic-execution-contracts/catalog.json",
    "packages/deterministic-execution-contracts/contracts/execution-intent.v1.json",
    "packages/deterministic-execution-contracts/contracts/execution-state-machine.v1.json",
    "packages/deterministic-execution-contracts/contracts/execution-simulation-report.v1.json",
    "packages/deterministic-execution-contracts/contracts/paper-order-log.v1.json",
    "packages/deterministic-execution-contracts/contracts/paper-fill-log.v1.json",
    "packages/deterministic-execution-contracts/contracts/paper-pnl-report.v1.json",
    "packages/deterministic-execution-contracts/contracts/paper-reconciliation-report.v1.json",
    "packages/shared-bootstrap",
    "services/replay-runner",
    "services/binance-historical-adapter",
    "services/backtest-runner",
    "services/binance-live-capture",
    "services/local-paper-engine",
    "services/execution-simulator",
    "services/risk-policy-evaluator",
    "services/contract-validation",
    "docs/architecture/component-map.md",
    "docs/review/inspector-review-artifacts.md",
    "docs/contracts/naming-rules.md",
)

PROHIBITED_SCOPE_PHRASES = (
    "No live exchange credentials in repository files, examples, configs, or docs.",
    "No live-money order placement.",
    "No live-money venue trading.",
    "Public Binance market-data connectivity is allowed for keyless backtesting, capture, and local paper trading.",
    "No keyed exchange endpoints in the default keyless mode.",
    "No public infrastructure deployment.",
    "No discretionary LLM-controlled trading loop.",
)

SERVICE_README_RULES = {
    "services/contract-validation/README.md": (
        "Validates schemas, docs, repository boundaries, and contract presence only.",
        "No deployment or venue runtime behavior belongs here.",
    ),
    "services/replay-runner/README.md": (
        "Offline replay only.",
        "must not connect to any real venue",
    ),
    "services/risk-policy-evaluator/README.md": (
        "Offline risk policy evaluation only.",
        "must not connect to any real venue",
    ),
    "services/execution-simulator/README.md": (
        "Offline deterministic execution simulation only.",
        "must not connect to any real venue",
    ),
    "services/binance-historical-adapter/README.md": (
        "Public Binance historical data only.",
        "must not use `USER_DATA` or `TRADE` endpoints.",
    ),
    "services/backtest-runner/README.md": (
        "Trade-driven historical backtests only.",
        "must not connect to any keyed Binance endpoint.",
    ),
    "services/binance-live-capture/README.md": (
        "Public Binance market-data capture only.",
        "must not use `USER_DATA` or `TRADE` endpoints.",
    ),
    "services/local-paper-engine/README.md": (
        "Local paper trading only.",
        "must not send orders to any venue.",
    ),
}

EXPECTED_PACKAGE_CONTRACTS = {
    "data-contracts": {
        "catalog_path": "packages/data-contracts/catalog.json",
        "contracts": {
            "perp-event-stream/v1": {
                "relative_path": "packages/data-contracts/contracts/perp-event-stream.v1.json",
                "kind": "market-data-stream",
            },
            "offline-replay-manifest/v1": {
                "relative_path": "packages/data-contracts/contracts/offline-replay-manifest.v1.json",
                "kind": "replay-manifest",
            },
            "binance-historical-dataset-manifest/v1": {
                "relative_path": "packages/data-contracts/contracts/binance-historical-dataset-manifest.v1.json",
                "kind": "historical-dataset-manifest",
            },
            "binance-live-capture-session/v1": {
                "relative_path": "packages/data-contracts/contracts/binance-live-capture-session.v1.json",
                "kind": "live-capture-session",
            },
        },
    },
    "research-contracts": {
        "catalog_path": "packages/research-contracts/catalog.json",
        "contracts": {
            "offline-research-run/v1": {
                "relative_path": "packages/research-contracts/contracts/offline-research-run.v1.json",
                "kind": "research-run",
            },
            "evaluation-report/v1": {
                "relative_path": "packages/research-contracts/contracts/evaluation-report.v1.json",
                "kind": "evaluation-report",
            },
            "trade-driven-backtest-report/v1": {
                "relative_path": "packages/research-contracts/contracts/trade-driven-backtest-report.v1.json",
                "kind": "backtest-report",
            },
        },
    },
    "risk-policy-contracts": {
        "catalog_path": "packages/risk-policy-contracts/catalog.json",
        "contracts": {
            "risk-envelope/v1": {
                "relative_path": "packages/risk-policy-contracts/contracts/risk-envelope.v1.json",
                "kind": "risk-envelope",
            },
            "risk-check-result/v1": {
                "relative_path": "packages/risk-policy-contracts/contracts/risk-check-result.v1.json",
                "kind": "risk-check-result",
            },
        },
    },
    "deterministic-execution-contracts": {
        "catalog_path": "packages/deterministic-execution-contracts/catalog.json",
        "contracts": {
            "execution-intent/v1": {
                "relative_path": "packages/deterministic-execution-contracts/contracts/execution-intent.v1.json",
                "kind": "execution-intent",
            },
            "execution-state-machine/v1": {
                "relative_path": "packages/deterministic-execution-contracts/contracts/execution-state-machine.v1.json",
                "kind": "execution-state-machine",
            },
            "execution-simulation-report/v1": {
                "relative_path": "packages/deterministic-execution-contracts/contracts/execution-simulation-report.v1.json",
                "kind": "execution-simulation-report",
            },
            "paper-order-log/v1": {
                "relative_path": "packages/deterministic-execution-contracts/contracts/paper-order-log.v1.json",
                "kind": "paper-order-log",
            },
            "paper-fill-log/v1": {
                "relative_path": "packages/deterministic-execution-contracts/contracts/paper-fill-log.v1.json",
                "kind": "paper-fill-log",
            },
            "paper-pnl-report/v1": {
                "relative_path": "packages/deterministic-execution-contracts/contracts/paper-pnl-report.v1.json",
                "kind": "paper-pnl-report",
            },
            "paper-reconciliation-report/v1": {
                "relative_path": "packages/deterministic-execution-contracts/contracts/paper-reconciliation-report.v1.json",
                "kind": "paper-reconciliation-report",
            },
        },
    },
}


@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str


def default_repo_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _read_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def _top_level_counts(repo_root: Path) -> dict[str, int]:
    return {
        "packages": len(list((repo_root / "packages").iterdir())),
        "services": len(list((repo_root / "services").iterdir())),
        "docs": len(list((repo_root / "docs").rglob("*"))),
        "tests": len(list((repo_root / "tests").rglob("*"))),
    }


def _append_check(checks: list[CheckResult], name: str, ok: bool, detail: str) -> None:
    checks.append(CheckResult(name=name, ok=ok, detail=detail))


def _validate_contract_catalog(repo_root: Path, package_name: str, checks: list[CheckResult]) -> None:
    config = EXPECTED_PACKAGE_CONTRACTS[package_name]
    catalog_path = repo_root / config["catalog_path"]
    try:
        catalog = _read_json(catalog_path)
    except Exception as exc:  # pragma: no cover - defensive error path
        _append_check(checks, f"{package_name}:catalog:json", False, f"unable to parse catalog.json: {exc}")
        return

    _append_check(
        checks,
        f"{package_name}:catalog:package",
        catalog.get("package") == package_name,
        f"catalog.json package must be exactly '{package_name}'",
    )

    contracts = catalog.get("contracts")
    contracts_dict = contracts if isinstance(contracts, dict) else {}
    _append_check(
        checks,
        f"{package_name}:catalog:contracts",
        isinstance(contracts, dict),
        "catalog.json must contain a 'contracts' object",
    )

    for contract_id, expected in config["contracts"].items():
        entry = contracts_dict.get(contract_id)
        entry_ok = isinstance(entry, dict)
        _append_check(
            checks,
            f"{package_name}:catalog:entry:{contract_id}",
            entry_ok,
            f"catalog.json must contain an object entry for {contract_id}",
        )
        if not entry_ok:
            continue
        _append_check(
            checks,
            f"{package_name}:catalog:path:{contract_id}",
            entry.get("path") == expected["relative_path"],
            f"catalog path for {contract_id} must be {expected['relative_path']}",
        )
        _append_check(
            checks,
            f"{package_name}:catalog:kind:{contract_id}",
            entry.get("kind") == expected["kind"],
            f"catalog kind for {contract_id} must be {expected['kind']}",
        )


def _validate_market_data_contract(repo_root: Path, checks: list[CheckResult]) -> None:
    path = repo_root / "packages/data-contracts/contracts/perp-event-stream.v1.json"
    try:
        contract = _read_json(path)
    except Exception as exc:  # pragma: no cover - defensive error path
        _append_check(checks, "market-data-contract:json", False, f"unable to parse market data contract: {exc}")
        return

    _append_check(
        checks,
        "market-data-contract:id",
        contract.get("contract_id") == "perp-event-stream/v1",
        "market data contract_id must be perp-event-stream/v1",
    )
    _append_check(
        checks,
        "market-data-contract:kind",
        contract.get("kind") == "market-data-stream",
        "market data contract kind must be market-data-stream",
    )
    common_fields = contract.get("required_common_fields")
    common_dict = common_fields if isinstance(common_fields, dict) else {}
    _append_check(
        checks,
        "market-data-contract:common-fields",
        {"ts", "symbol", "event"}.issubset(common_dict.keys()),
        "market data contract must require ts, symbol, and event common fields",
    )
    event_types = contract.get("event_types")
    event_dict = event_types if isinstance(event_types, dict) else {}
    _append_check(
        checks,
        "market-data-contract:event-types",
        {"book_snapshot", "trade"}.issubset(event_dict.keys()),
        "market data contract must define book_snapshot and trade event types",
    )


def _validate_replay_manifest_contract(repo_root: Path, checks: list[CheckResult]) -> None:
    path = repo_root / "packages/data-contracts/contracts/offline-replay-manifest.v1.json"
    try:
        contract = _read_json(path)
    except Exception as exc:  # pragma: no cover - defensive error path
        _append_check(checks, "replay-manifest-contract:json", False, f"unable to parse replay manifest contract: {exc}")
        return

    _append_check(
        checks,
        "replay-manifest-contract:id",
        contract.get("contract_id") == "offline-replay-manifest/v1",
        "replay manifest contract_id must be offline-replay-manifest/v1",
    )
    _append_check(
        checks,
        "replay-manifest-contract:kind",
        contract.get("kind") == "replay-manifest",
        "replay manifest contract kind must be replay-manifest",
    )
    _append_check(
        checks,
        "replay-manifest-contract:mode",
        contract.get("mode") == "offline",
        "replay manifest contract mode must be offline",
    )
    top_level_fields = contract.get("required_top_level_fields")
    top_level_list = top_level_fields if isinstance(top_level_fields, list) else []
    _append_check(
        checks,
        "replay-manifest-contract:top-level-fields",
        {"run_id", "mode", "dataset", "contracts", "inputs", "outputs", "research", "risk", "execution"}.issubset(set(top_level_list)),
        "replay manifest contract must require run_id, mode, dataset, contracts, inputs, outputs, research, risk, and execution",
    )
    bindings = contract.get("required_contract_bindings")
    bindings_list = bindings if isinstance(bindings, list) else []
    _append_check(
        checks,
        "replay-manifest-contract:bindings",
        {
            "catalog",
            "market_data",
            "replay_manifest",
            "research_catalog",
            "research_run",
            "evaluation_report",
            "risk_catalog",
            "risk_envelope",
            "risk_check_result",
            "execution_catalog",
            "execution_intent",
            "execution_state_machine",
            "execution_simulation_report",
        }.issubset(set(bindings_list)),
        "replay manifest contract must require data, research, risk, and execution contract bindings",
    )
    research_fields = contract.get("required_research_fields")
    research_field_list = research_fields if isinstance(research_fields, list) else []
    _append_check(
        checks,
        "replay-manifest-contract:research-fields",
        {"experiment_id", "hypothesis_id", "owner", "evaluation_contract"}.issubset(set(research_field_list)),
        "replay manifest contract must require experiment_id, hypothesis_id, owner, and evaluation_contract",
    )
    risk_fields = contract.get("required_risk_fields")
    risk_field_list = risk_fields if isinstance(risk_fields, list) else []
    _append_check(
        checks,
        "replay-manifest-contract:risk-fields",
        {"envelope", "observed"}.issubset(set(risk_field_list)),
        "replay manifest contract must require envelope and observed risk sections",
    )
    risk_observed_fields = contract.get("required_risk_observed_fields")
    risk_observed_field_list = risk_observed_fields if isinstance(risk_observed_fields, list) else []
    _append_check(
        checks,
        "replay-manifest-contract:risk-observed-fields",
        {"position_notional", "daily_loss_pct", "drawdown_pct"}.issubset(set(risk_observed_field_list)),
        "replay manifest contract must require the observed risk metrics for offline evaluation",
    )
    execution_fields = contract.get("required_execution_fields")
    execution_field_list = execution_fields if isinstance(execution_fields, list) else []
    _append_check(
        checks,
        "replay-manifest-contract:execution-fields",
        {"intent", "transition_path"}.issubset(set(execution_field_list)),
        "replay manifest contract must require execution intent and transition_path",
    )
    expected_run_artifacts = contract.get("expected_run_artifacts")
    expected_run_artifact_list = expected_run_artifacts if isinstance(expected_run_artifacts, list) else []
    _append_check(
        checks,
        "replay-manifest-contract:expected-run-artifacts",
        {
            "plan.json",
            "status.json",
            "evaluation-template.json",
            "research-run.json",
            "risk-check-result.json",
            "execution-simulation-report.json",
            "evaluation-report.json",
        }.issubset(set(expected_run_artifact_list)),
        "replay manifest contract must describe the approved Phase 2 run artifacts",
    )


def _validate_research_contracts(repo_root: Path, checks: list[CheckResult]) -> None:
    run_path = repo_root / "packages/research-contracts/contracts/offline-research-run.v1.json"
    report_path = repo_root / "packages/research-contracts/contracts/evaluation-report.v1.json"

    try:
        run_contract = _read_json(run_path)
        report_contract = _read_json(report_path)
    except Exception as exc:  # pragma: no cover - defensive error path
        _append_check(checks, "research-contracts:json", False, f"unable to parse research contracts: {exc}")
        return

    _append_check(
        checks,
        "research-run-contract:id",
        run_contract.get("contract_id") == "offline-research-run/v1",
        "research run contract_id must be offline-research-run/v1",
    )
    required_research_fields = run_contract.get("required_research_fields")
    required_research_list = required_research_fields if isinstance(required_research_fields, list) else []
    _append_check(
        checks,
        "research-run-contract:required-research-fields",
        {"experiment_id", "hypothesis_id", "owner", "evaluation_contract"}.issubset(set(required_research_list)),
        "research run contract must require experiment_id, hypothesis_id, owner, and evaluation_contract",
    )
    output_artifacts = run_contract.get("required_output_artifacts")
    output_artifact_list = output_artifacts if isinstance(output_artifacts, list) else []
    _append_check(
        checks,
        "research-run-contract:output-artifacts",
        {
            "plan.json",
            "status.json",
            "evaluation-template.json",
            "research-run.json",
            "risk-check-result.json",
            "execution-simulation-report.json",
            "evaluation-report.json",
        }.issubset(set(output_artifact_list)),
        "research run contract must require the approved Phase 2 output artifacts",
    )
    required_run_fields = run_contract.get("required_run_fields")
    required_run_field_list = required_run_fields if isinstance(required_run_fields, list) else []
    _append_check(
        checks,
        "research-run-contract:required-run-fields",
        {"contractId", "run_id", "dataset", "research", "summary", "notes"}.issubset(set(required_run_field_list)),
        "research run contract must require contractId, run_id, dataset, research, summary, and notes",
    )
    required_summary_fields = run_contract.get("required_summary_fields")
    required_summary_field_list = required_summary_fields if isinstance(required_summary_fields, list) else []
    _append_check(
        checks,
        "research-run-contract:required-summary-fields",
        {"event_count", "input_count", "trade_event_count", "book_snapshot_count", "symbol_count"}.issubset(
            set(required_summary_field_list)
        ),
        "research run contract must require the Phase 2 summary metrics",
    )

    _append_check(
        checks,
        "evaluation-report-contract:id",
        report_contract.get("contract_id") == "evaluation-report/v1",
        "evaluation report contract_id must be evaluation-report/v1",
    )
    required_fields = report_contract.get("required_fields")
    required_field_list = required_fields if isinstance(required_fields, list) else []
    _append_check(
        checks,
        "evaluation-report-contract:required-fields",
        {"run_id", "status", "metrics", "notes"}.issubset(set(required_field_list)),
        "evaluation report contract must require run_id, status, metrics, and notes",
    )
    statuses = report_contract.get("allowed_statuses")
    status_list = statuses if isinstance(statuses, list) else []
    _append_check(
        checks,
        "evaluation-report-contract:allowed-statuses",
        {"planned", "complete", "invalidated"}.issubset(set(status_list)),
        "evaluation report contract must allow planned, complete, and invalidated statuses",
    )


def _validate_risk_contracts(repo_root: Path, checks: list[CheckResult]) -> None:
    envelope_path = repo_root / "packages/risk-policy-contracts/contracts/risk-envelope.v1.json"
    result_path = repo_root / "packages/risk-policy-contracts/contracts/risk-check-result.v1.json"

    try:
        envelope = _read_json(envelope_path)
        result = _read_json(result_path)
    except Exception as exc:  # pragma: no cover - defensive error path
        _append_check(checks, "risk-contracts:json", False, f"unable to parse risk contracts: {exc}")
        return

    _append_check(
        checks,
        "risk-envelope-contract:id",
        envelope.get("contract_id") == "risk-envelope/v1",
        "risk envelope contract_id must be risk-envelope/v1",
    )
    limit_fields = envelope.get("required_limit_fields")
    limit_field_list = limit_fields if isinstance(limit_fields, list) else []
    _append_check(
        checks,
        "risk-envelope-contract:limit-fields",
        {"max_position_notional", "max_daily_loss_pct", "max_drawdown_pct"}.issubset(set(limit_field_list)),
        "risk envelope contract must require max_position_notional, max_daily_loss_pct, and max_drawdown_pct",
    )

    _append_check(
        checks,
        "risk-check-result-contract:id",
        result.get("contract_id") == "risk-check-result/v1",
        "risk check result contract_id must be risk-check-result/v1",
    )
    result_fields = result.get("required_fields")
    result_field_list = result_fields if isinstance(result_fields, list) else []
    _append_check(
        checks,
        "risk-check-result-contract:required-fields",
        {
            "contractId",
            "run_id",
            "policy_id",
            "result",
            "violations",
            "evaluated_at",
            "checked_limits",
            "observed_values",
            "notes",
        }.issubset(set(result_field_list)),
        "risk check result contract must require the approved Phase 2 result fields",
    )
    checked_limit_fields = result.get("required_checked_limit_fields")
    checked_limit_field_list = checked_limit_fields if isinstance(checked_limit_fields, list) else []
    _append_check(
        checks,
        "risk-check-result-contract:checked-limit-fields",
        {"max_position_notional", "max_daily_loss_pct", "max_drawdown_pct"}.issubset(set(checked_limit_field_list)),
        "risk check result contract must require the evaluated limit fields",
    )
    observed_fields = result.get("required_observed_fields")
    observed_field_list = observed_fields if isinstance(observed_fields, list) else []
    _append_check(
        checks,
        "risk-check-result-contract:observed-fields",
        {"position_notional", "daily_loss_pct", "drawdown_pct"}.issubset(set(observed_field_list)),
        "risk check result contract must require the observed risk values",
    )
    allowed_results = result.get("allowed_results")
    allowed_result_list = allowed_results if isinstance(allowed_results, list) else []
    _append_check(
        checks,
        "risk-check-result-contract:allowed-results",
        {"pass", "fail", "not-run"}.issubset(set(allowed_result_list)),
        "risk check result contract must allow pass, fail, and not-run results",
    )


def _validate_execution_contracts(repo_root: Path, checks: list[CheckResult]) -> None:
    intent_path = repo_root / "packages/deterministic-execution-contracts/contracts/execution-intent.v1.json"
    state_machine_path = repo_root / "packages/deterministic-execution-contracts/contracts/execution-state-machine.v1.json"

    try:
        intent = _read_json(intent_path)
        state_machine = _read_json(state_machine_path)
    except Exception as exc:  # pragma: no cover - defensive error path
        _append_check(checks, "execution-contracts:json", False, f"unable to parse deterministic execution contracts: {exc}")
        return

    _append_check(
        checks,
        "execution-intent-contract:id",
        intent.get("contract_id") == "execution-intent/v1",
        "execution intent contract_id must be execution-intent/v1",
    )
    required_fields = intent.get("required_fields")
    required_field_list = required_fields if isinstance(required_fields, list) else []
    _append_check(
        checks,
        "execution-intent-contract:required-fields",
        {"intent_id", "symbol", "side", "quantity", "time_in_force"}.issubset(set(required_field_list)),
        "execution intent contract must require intent_id, symbol, side, quantity, and time_in_force",
    )
    allowed_sides = intent.get("allowed_sides")
    allowed_side_list = allowed_sides if isinstance(allowed_sides, list) else []
    _append_check(
        checks,
        "execution-intent-contract:allowed-sides",
        {"buy", "sell"}.issubset(set(allowed_side_list)),
        "execution intent contract must allow buy and sell sides",
    )

    _append_check(
        checks,
        "execution-state-machine-contract:id",
        state_machine.get("contract_id") == "execution-state-machine/v1",
        "execution state machine contract_id must be execution-state-machine/v1",
    )
    states = state_machine.get("states")
    state_list = states if isinstance(states, list) else []
    _append_check(
        checks,
        "execution-state-machine-contract:states",
        {"draft", "validated", "rejected", "simulated"}.issubset(set(state_list)),
        "execution state machine contract must define draft, validated, rejected, and simulated states",
    )
    _append_check(
        checks,
        "execution-state-machine-contract:initial-state",
        state_machine.get("initial_state") == "draft",
        "execution state machine initial_state must be draft",
    )
    terminal_states = state_machine.get("terminal_states")
    terminal_state_list = terminal_states if isinstance(terminal_states, list) else []
    _append_check(
        checks,
        "execution-state-machine-contract:terminal-states",
        {"rejected", "simulated"}.issubset(set(terminal_state_list)),
        "execution state machine terminal_states must include rejected and simulated",
    )
    allowed_transitions = state_machine.get("allowed_transitions")
    allowed_transition_dict = allowed_transitions if isinstance(allowed_transitions, dict) else {}
    _append_check(
        checks,
        "execution-state-machine-contract:allowed-transitions",
        {"draft", "validated", "rejected", "simulated"}.issubset(set(allowed_transition_dict.keys())),
        "execution state machine must define allowed transitions for all declared states",
    )

    simulation_report_path = repo_root / "packages/deterministic-execution-contracts/contracts/execution-simulation-report.v1.json"
    try:
        simulation_report = _read_json(simulation_report_path)
    except Exception as exc:  # pragma: no cover - defensive error path
        _append_check(
            checks,
            "execution-simulation-report-contract:json",
            False,
            f"unable to parse execution simulation report contract: {exc}",
        )
        return

    _append_check(
        checks,
        "execution-simulation-report-contract:id",
        simulation_report.get("contract_id") == "execution-simulation-report/v1",
        "execution simulation report contract_id must be execution-simulation-report/v1",
    )
    report_fields = simulation_report.get("required_fields")
    report_field_list = report_fields if isinstance(report_fields, list) else []
    _append_check(
        checks,
        "execution-simulation-report-contract:required-fields",
        {
            "contractId",
            "run_id",
            "intent_id",
            "initial_state",
            "final_state",
            "transition_log",
            "evaluated_at",
            "notes",
        }.issubset(set(report_field_list)),
        "execution simulation report contract must require the approved Phase 2 fields",
    )
    allowed_final_states = simulation_report.get("allowed_final_states")
    allowed_final_state_list = allowed_final_states if isinstance(allowed_final_states, list) else []
    _append_check(
        checks,
        "execution-simulation-report-contract:allowed-final-states",
        {"rejected", "simulated"}.issubset(set(allowed_final_state_list)),
        "execution simulation report contract must allow rejected and simulated final states",
    )


def validate_repository(repo_root: Path) -> dict[str, object]:
    readme = _read_text(repo_root / "README.md")
    prohibited_scope = _read_text(repo_root / "docs/boundaries/prohibited-scope.md")

    checks: list[CheckResult] = []

    for relative_path in REQUIRED_PATHS:
        target = repo_root / relative_path
        _append_check(
            checks,
            f"path:{relative_path}",
            target.exists(),
            f"required path {'present' if target.exists() else 'missing'}: {relative_path}",
        )

    for phrase in PROHIBITED_SCOPE_PHRASES:
        _append_check(
            checks,
            f"readme-scope:{phrase}",
            phrase in readme,
            f"README {'contains' if phrase in readme else 'is missing'} required scope phrase",
        )
        _append_check(
            checks,
            f"boundary-doc:{phrase}",
            phrase in prohibited_scope,
            f"prohibited-scope doc {'contains' if phrase in prohibited_scope else 'is missing'} required scope phrase",
        )

    for relative_path, phrases in SERVICE_README_RULES.items():
        text = _read_text(repo_root / relative_path)
        for phrase in phrases:
            _append_check(
                checks,
                f"service-readme:{relative_path}:{phrase}",
                phrase in text,
                f"{relative_path} {'contains' if phrase in text else 'is missing'} expected boundary phrase",
            )

    for package_name in EXPECTED_PACKAGE_CONTRACTS:
        _validate_contract_catalog(repo_root, package_name, checks)
    _validate_market_data_contract(repo_root, checks)
    _validate_replay_manifest_contract(repo_root, checks)
    _validate_research_contracts(repo_root, checks)
    _validate_risk_contracts(repo_root, checks)
    _validate_execution_contracts(repo_root, checks)

    failed = [asdict(check) for check in checks if not check.ok]
    counts = _top_level_counts(repo_root)
    return {
        "ok": not failed,
        "repoRoot": str(repo_root),
        "checked": len(checks),
        "failed": failed,
        "counts": counts,
        "checks": [asdict(check) for check in checks],
    }
