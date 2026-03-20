from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path


RUNS_ROOT_RELATIVE = Path("services/replay-runner/runs")


def default_repo_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _load_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _resolve_catalog_contract(
    repo_root: Path, catalog_rel: str, contract_id: str
) -> tuple[Path, dict[str, object]]:
    catalog = _load_json((repo_root / catalog_rel).resolve())
    contracts = catalog.get("contracts")
    if not isinstance(contracts, dict):
        raise ValueError("execution contract catalog must contain a 'contracts' object")
    entry = contracts.get(contract_id)
    if not isinstance(entry, dict):
        raise ValueError(f"execution contract id not found in catalog: {contract_id}")
    contract_path_rel = entry.get("path")
    if not isinstance(contract_path_rel, str) or not contract_path_rel:
        raise ValueError(f"catalog entry for {contract_id} must include a non-empty path")
    contract = _load_json((repo_root / contract_path_rel).resolve())
    if contract.get("contract_id") != contract_id:
        raise ValueError(f"execution contract file id does not match requested binding: {contract_id}")
    return Path(contract_path_rel), contract


def _resolve_run_root(repo_root: Path, run_root_arg: Path) -> Path:
    runs_root = (repo_root / RUNS_ROOT_RELATIVE).resolve()
    candidate = run_root_arg if run_root_arg.is_absolute() else (Path.cwd() / run_root_arg)
    run_root = candidate.resolve(strict=False)
    if not run_root.is_relative_to(runs_root):
        raise ValueError("run root must stay under services/replay-runner/runs/")
    if not run_root.exists():
        raise ValueError(f"run root does not exist: {run_root}")
    if not (run_root / "plan.json").is_file():
        raise ValueError("run root missing plan.json")
    if not (run_root / "risk-check-result.json").is_file():
        raise ValueError("run root missing risk-check-result.json")
    return run_root


def _validate_intent(intent: dict[str, object], contract: dict[str, object]) -> None:
    required_fields = contract.get("required_fields")
    required_field_list = required_fields if isinstance(required_fields, list) else []
    for field_name in required_field_list:
        value = intent.get(field_name)
        if field_name == "quantity":
            if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
                raise ValueError("prepared plan execution.intent.quantity must be a positive number")
            continue
        if not isinstance(value, str) or not value:
            raise ValueError(f"prepared plan execution.intent.{field_name} must be a non-empty string")

    allowed_sides = contract.get("allowed_sides")
    allowed_side_list = allowed_sides if isinstance(allowed_sides, list) else []
    if intent["side"] not in allowed_side_list:
        raise ValueError("prepared plan execution intent side is not allowed by the execution contract")


def _validate_report(result: dict[str, object], contract: dict[str, object]) -> None:
    if result.get("contractId") != contract.get("contract_id"):
        raise ValueError("generated execution report contractId does not match the bound execution report contract")

    required_fields = contract.get("required_fields")
    required_field_list = required_fields if isinstance(required_fields, list) else []
    for field_name in required_field_list:
        if field_name not in result:
            raise ValueError(f"generated execution report missing required field: {field_name}")

    allowed_final_states = contract.get("allowed_final_states")
    allowed_final_state_list = allowed_final_states if isinstance(allowed_final_states, list) else []
    if result.get("final_state") not in allowed_final_state_list:
        raise ValueError("generated execution report final_state is not allowed by the execution report contract")

    transition_log = result.get("transition_log")
    if not isinstance(transition_log, list):
        raise ValueError("generated execution report must contain a transition_log list")
    required_transition_fields = contract.get("required_transition_fields")
    required_transition_field_list = required_transition_fields if isinstance(required_transition_fields, list) else []
    for entry in transition_log:
        if not isinstance(entry, dict):
            raise ValueError("generated execution report transition_log entries must be objects")
        for field_name in required_transition_field_list:
            if field_name not in entry:
                raise ValueError(f"generated execution report transition entry missing field: {field_name}")


def simulate_run_root(repo_root: Path, run_root_arg: Path) -> dict[str, object]:
    run_root = _resolve_run_root(repo_root, run_root_arg)
    plan = _load_json(run_root / "plan.json")
    risk_result = _load_json(run_root / "risk-check-result.json")
    if risk_result.get("result") != "pass":
        raise ValueError("risk policy must pass before execution simulation")

    contracts = plan.get("contracts")
    if not isinstance(contracts, dict):
        raise ValueError("prepared plan must contain a contracts object")
    execution_catalog = contracts.get("executionCatalog")
    execution_intent = contracts.get("executionIntent")
    execution_state_machine = contracts.get("executionStateMachine")
    execution_simulation_report = contracts.get("executionSimulationReport")
    if not isinstance(execution_catalog, str) or not execution_catalog:
        raise ValueError("prepared plan must contain contracts.executionCatalog")
    if not isinstance(execution_intent, dict):
        raise ValueError("prepared plan must contain contracts.executionIntent")
    if not isinstance(execution_state_machine, dict):
        raise ValueError("prepared plan must contain contracts.executionStateMachine")
    if not isinstance(execution_simulation_report, dict):
        raise ValueError("prepared plan must contain contracts.executionSimulationReport")

    intent_id = execution_intent.get("id")
    state_machine_id = execution_state_machine.get("id")
    report_id = execution_simulation_report.get("id")
    if not isinstance(intent_id, str) or not intent_id:
        raise ValueError("prepared plan must bind a non-empty execution intent contract id")
    if not isinstance(state_machine_id, str) or not state_machine_id:
        raise ValueError("prepared plan must bind a non-empty execution state machine contract id")
    if not isinstance(report_id, str) or not report_id:
        raise ValueError("prepared plan must bind a non-empty execution simulation report contract id")

    _, intent_contract = _resolve_catalog_contract(repo_root, execution_catalog, intent_id)
    _, state_machine_contract = _resolve_catalog_contract(repo_root, execution_catalog, state_machine_id)
    _, report_contract = _resolve_catalog_contract(repo_root, execution_catalog, report_id)

    execution = plan.get("execution")
    if not isinstance(execution, dict):
        raise ValueError("prepared plan must contain an execution object")
    intent = execution.get("intent")
    transition_path = execution.get("transition_path")
    if not isinstance(intent, dict):
        raise ValueError("prepared plan execution.intent must be an object")
    if not isinstance(transition_path, list) or not transition_path:
        raise ValueError("prepared plan execution.transition_path must be a non-empty list")

    _validate_intent(intent, intent_contract)

    initial_state = state_machine_contract.get("initial_state")
    if not isinstance(initial_state, str) or not initial_state:
        raise ValueError("execution state machine must define a non-empty initial_state")
    allowed_transitions = state_machine_contract.get("allowed_transitions")
    allowed_transition_dict = allowed_transitions if isinstance(allowed_transitions, dict) else {}

    current_state = initial_state
    transition_log: list[dict[str, object]] = []
    rejection_reason: str | None = None
    for next_state in transition_path:
        if not isinstance(next_state, str) or not next_state:
            raise ValueError("prepared plan execution.transition_path entries must be non-empty strings")
        allowed_next_states = allowed_transition_dict.get(current_state)
        if not isinstance(allowed_next_states, list):
            raise ValueError(f"execution state machine missing allowed transitions for state: {current_state}")
        if next_state not in allowed_next_states:
            transition_log.append({"from": current_state, "to": next_state, "status": "rejected"})
            rejection_reason = f"invalid transition: {current_state} -> {next_state}"
            current_state = "rejected"
            break
        transition_log.append({"from": current_state, "to": next_state, "status": "accepted"})
        current_state = next_state

    if rejection_reason is None and current_state != "simulated":
        transition_log.append({"from": current_state, "to": current_state, "status": "rejected"})
        rejection_reason = "execution transition path did not reach simulated"
        current_state = "rejected"

    result = {
        "contractId": report_id,
        "run_id": plan.get("runId"),
        "intent_id": intent.get("intent_id"),
        "initial_state": initial_state,
        "final_state": current_state,
        "transition_log": transition_log,
        "evaluated_at": datetime.now(UTC).isoformat(),
        "notes": [
            "Offline deterministic execution simulation completed without network access.",
            f"Intent side: {intent['side']}",
            rejection_reason or "Transition path reached simulated successfully.",
        ],
    }
    _validate_report(result, report_contract)

    result_path = run_root / "execution-simulation-report.json"
    _write_json(result_path, result)
    return {
        **result,
        "runRoot": str(run_root),
        "resultPath": str(result_path),
    }
