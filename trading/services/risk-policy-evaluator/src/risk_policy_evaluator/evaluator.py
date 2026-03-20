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
    catalog_path = (repo_root / catalog_rel).resolve()
    catalog = _load_json(catalog_path)
    contracts = catalog.get("contracts")
    if not isinstance(contracts, dict):
        raise ValueError("risk contract catalog must contain a 'contracts' object")

    entry = contracts.get(contract_id)
    if not isinstance(entry, dict):
        raise ValueError(f"risk contract id not found in catalog: {contract_id}")

    contract_path_rel = entry.get("path")
    if not isinstance(contract_path_rel, str) or not contract_path_rel:
        raise ValueError(f"catalog entry for {contract_id} must include a non-empty path")

    contract_path = (repo_root / contract_path_rel).resolve()
    contract = _load_json(contract_path)
    if contract.get("contract_id") != contract_id:
        raise ValueError(f"risk contract file id does not match requested binding: {contract_id}")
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
    return run_root


def _validate_envelope(envelope: dict[str, object], contract: dict[str, object]) -> None:
    metadata_fields = contract.get("required_metadata_fields")
    metadata_field_list = metadata_fields if isinstance(metadata_fields, list) else []
    for field_name in metadata_field_list:
        value = envelope.get(field_name)
        if not isinstance(value, str) or not value:
            raise ValueError(f"risk envelope missing required metadata field: {field_name}")

    limit_fields = contract.get("required_limit_fields")
    limit_field_list = limit_fields if isinstance(limit_fields, list) else []
    for field_name in limit_field_list:
        value = envelope.get(field_name)
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ValueError(f"risk envelope field must be numeric: {field_name}")
        if value < 0:
            raise ValueError(f"risk envelope field must be non-negative: {field_name}")


def _validate_result_payload(result: dict[str, object], contract: dict[str, object]) -> None:
    if result.get("contractId") != contract.get("contract_id"):
        raise ValueError("generated risk result contractId does not match the bound risk contract")

    required_fields = contract.get("required_fields")
    required_field_list = required_fields if isinstance(required_fields, list) else []
    for field_name in required_field_list:
        if field_name not in result:
            raise ValueError(f"generated risk result missing required field: {field_name}")

    allowed_results = contract.get("allowed_results")
    allowed_result_list = allowed_results if isinstance(allowed_results, list) else []
    if result.get("result") not in allowed_result_list:
        raise ValueError("generated risk result uses an unsupported result value")

    checked_limits = result.get("checked_limits")
    if not isinstance(checked_limits, dict):
        raise ValueError("generated risk result must contain a checked_limits object")
    required_checked_limit_fields = contract.get("required_checked_limit_fields")
    checked_limit_field_list = required_checked_limit_fields if isinstance(required_checked_limit_fields, list) else []
    for field_name in checked_limit_field_list:
        if field_name not in checked_limits:
            raise ValueError(f"generated risk result checked_limits missing field: {field_name}")

    observed_values = result.get("observed_values")
    if not isinstance(observed_values, dict):
        raise ValueError("generated risk result must contain an observed_values object")
    required_observed_fields = contract.get("required_observed_fields")
    observed_field_list = required_observed_fields if isinstance(required_observed_fields, list) else []
    for field_name in observed_field_list:
        if field_name not in observed_values:
            raise ValueError(f"generated risk result observed_values missing field: {field_name}")

    violations = result.get("violations")
    if not isinstance(violations, list):
        raise ValueError("generated risk result must contain a violations list")


def evaluate_run_root(repo_root: Path, run_root_arg: Path) -> dict[str, object]:
    run_root = _resolve_run_root(repo_root, run_root_arg)
    plan = _load_json(run_root / "plan.json")

    contracts = plan.get("contracts")
    if not isinstance(contracts, dict):
        raise ValueError("prepared plan must contain a contracts object")
    risk_catalog = contracts.get("riskCatalog")
    risk_envelope = contracts.get("riskEnvelope")
    risk_check_result = contracts.get("riskCheckResult")
    if not isinstance(risk_catalog, str) or not risk_catalog:
        raise ValueError("prepared plan must contain contracts.riskCatalog")
    if not isinstance(risk_envelope, dict):
        raise ValueError("prepared plan must contain contracts.riskEnvelope")
    if not isinstance(risk_check_result, dict):
        raise ValueError("prepared plan must contain contracts.riskCheckResult")

    envelope_id = risk_envelope.get("id")
    result_id = risk_check_result.get("id")
    if not isinstance(envelope_id, str) or not envelope_id:
        raise ValueError("prepared plan must bind a non-empty risk envelope contract id")
    if not isinstance(result_id, str) or not result_id:
        raise ValueError("prepared plan must bind a non-empty risk result contract id")

    _, envelope_contract = _resolve_catalog_contract(repo_root, risk_catalog, envelope_id)
    _, result_contract = _resolve_catalog_contract(repo_root, risk_catalog, result_id)

    risk = plan.get("risk")
    if not isinstance(risk, dict):
        raise ValueError("prepared plan must contain a risk object")
    envelope = risk.get("envelope")
    observed = risk.get("observed")
    if not isinstance(envelope, dict):
        raise ValueError("prepared plan risk.envelope must be an object")
    if not isinstance(observed, dict):
        raise ValueError("prepared plan risk.observed must be an object")

    _validate_envelope(envelope, envelope_contract)

    observed_fields = ("position_notional", "daily_loss_pct", "drawdown_pct")
    for field_name in observed_fields:
        value = observed.get(field_name)
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ValueError(f"prepared plan risk.observed.{field_name} must be numeric")

    violations: list[dict[str, object]] = []
    comparisons = (
        ("max_position_notional", "position_notional"),
        ("max_daily_loss_pct", "daily_loss_pct"),
        ("max_drawdown_pct", "drawdown_pct"),
    )
    for limit_field, observed_field in comparisons:
        limit_value = float(envelope[limit_field])
        observed_value = float(observed[observed_field])
        if observed_value > limit_value:
            violations.append(
                {
                    "code": f"{limit_field}_exceeded",
                    "limit_field": limit_field,
                    "observed_field": observed_field,
                    "limit_value": limit_value,
                    "observed_value": observed_value,
                }
            )

    result = {
        "contractId": result_id,
        "run_id": plan.get("runId"),
        "policy_id": envelope.get("policy_id"),
        "result": "fail" if violations else "pass",
        "violations": violations,
        "evaluated_at": datetime.now(UTC).isoformat(),
        "checked_limits": {
            "max_position_notional": envelope["max_position_notional"],
            "max_daily_loss_pct": envelope["max_daily_loss_pct"],
            "max_drawdown_pct": envelope["max_drawdown_pct"],
        },
        "observed_values": {
            "position_notional": observed["position_notional"],
            "daily_loss_pct": observed["daily_loss_pct"],
            "drawdown_pct": observed["drawdown_pct"],
        },
        "notes": [
            "Offline risk policy evaluation completed without network access.",
            f"Policy owner: {envelope['owner']}",
        ],
    }
    _validate_result_payload(result, result_contract)

    result_path = run_root / "risk-check-result.json"
    _write_json(result_path, result)

    return {
        **result,
        "runRoot": str(run_root),
        "resultPath": str(result_path),
    }
