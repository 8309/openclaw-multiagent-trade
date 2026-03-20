from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import shutil
import subprocess


RUN_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]*$")


@dataclass
class ReplayInput:
    name: str
    path: Path
    size_bytes: int
    line_count: int


@dataclass
class ContractBundle:
    catalog_path: Path
    market_data_id: str
    market_data_path: Path
    market_data_contract: dict[str, object]
    replay_manifest_id: str
    replay_manifest_path: Path
    replay_manifest_contract: dict[str, object]
    research_catalog_path: Path
    research_run_id: str
    research_run_path: Path
    research_run_contract: dict[str, object]
    evaluation_report_id: str
    evaluation_report_path: Path
    evaluation_report_contract: dict[str, object]
    risk_catalog_path: Path
    risk_envelope_id: str
    risk_envelope_path: Path
    risk_envelope_contract: dict[str, object]
    risk_check_result_id: str
    risk_check_result_path: Path
    risk_check_result_contract: dict[str, object]
    execution_catalog_path: Path
    execution_intent_id: str
    execution_intent_path: Path
    execution_intent_contract: dict[str, object]
    execution_state_machine_id: str
    execution_state_machine_path: Path
    execution_state_machine_contract: dict[str, object]
    execution_simulation_report_id: str
    execution_simulation_report_path: Path
    execution_simulation_report_contract: dict[str, object]


def default_repo_root() -> Path:
    return Path(__file__).resolve().parents[4]


def default_runs_root(repo_root: Path) -> Path:
    return repo_root / "services" / "replay-runner" / "runs"


def _load_manifest(manifest_path: Path) -> dict[str, object]:
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def _load_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _validate_relative_path(relative_path: str) -> None:
    candidate = Path(relative_path)
    if candidate.is_absolute() or ".." in candidate.parts or "://" in relative_path:
        raise ValueError(f"unsafe manifest path: {relative_path}")


def _resolve_repo_path(
    repo_root: Path,
    relative_path: str,
    *,
    must_exist: bool,
    label: str,
) -> Path:
    _validate_relative_path(relative_path)
    candidate = (repo_root / relative_path).resolve(strict=False)
    repo_root_resolved = repo_root.resolve()
    if not candidate.is_relative_to(repo_root_resolved):
        raise ValueError(f"unsafe manifest path: {relative_path}")
    if must_exist and not candidate.exists():
        raise ValueError(f"{label} does not exist: {relative_path}")
    return candidate


def _resolve_catalog_contract(
    repo_root: Path, catalog_rel: str, contract_id: str
) -> tuple[Path, Path, dict[str, object]]:
    catalog_path = _resolve_repo_path(
        repo_root,
        catalog_rel,
        must_exist=True,
        label="contract catalog",
    )

    catalog = _load_json(catalog_path)
    catalog_contracts = catalog.get("contracts")
    if not isinstance(catalog_contracts, dict):
        raise ValueError("contract catalog must contain a 'contracts' object")

    entry = catalog_contracts.get(contract_id)
    if not isinstance(entry, dict):
        raise ValueError(f"contract id not found in catalog: {contract_id}")

    contract_path_rel = entry.get("path")
    if not isinstance(contract_path_rel, str) or not contract_path_rel:
        raise ValueError(f"catalog entry for {contract_id} must include a non-empty path")

    contract_path = _resolve_repo_path(
        repo_root,
        contract_path_rel,
        must_exist=True,
        label="contract file",
    )
    contract = _load_json(contract_path)
    if contract.get("contract_id") != contract_id:
        raise ValueError(f"contract file id does not match requested binding: {contract_id}")

    return Path(catalog_rel), Path(contract_path_rel), contract


def _resolve_contracts(repo_root: Path, manifest: dict[str, object]) -> ContractBundle:
    contracts = manifest.get("contracts")
    if not isinstance(contracts, dict):
        raise ValueError("manifest must contain a 'contracts' object")

    catalog_rel = contracts.get("catalog")
    market_data_id = contracts.get("market_data")
    replay_manifest_id = contracts.get("replay_manifest")
    research_catalog_rel = contracts.get("research_catalog")
    research_run_id = contracts.get("research_run")
    evaluation_report_id = contracts.get("evaluation_report")
    risk_catalog_rel = contracts.get("risk_catalog")
    risk_envelope_id = contracts.get("risk_envelope")
    risk_check_result_id = contracts.get("risk_check_result")
    execution_catalog_rel = contracts.get("execution_catalog")
    execution_intent_id = contracts.get("execution_intent")
    execution_state_machine_id = contracts.get("execution_state_machine")
    execution_simulation_report_id = contracts.get("execution_simulation_report")

    if not isinstance(catalog_rel, str) or not catalog_rel:
        raise ValueError("manifest contracts.catalog must be a non-empty string")
    if not isinstance(market_data_id, str) or not market_data_id:
        raise ValueError("manifest contracts.market_data must be a non-empty string")
    if not isinstance(replay_manifest_id, str) or not replay_manifest_id:
        raise ValueError("manifest contracts.replay_manifest must be a non-empty string")
    if not isinstance(research_catalog_rel, str) or not research_catalog_rel:
        raise ValueError("manifest contracts.research_catalog must be a non-empty string")
    if not isinstance(research_run_id, str) or not research_run_id:
        raise ValueError("manifest contracts.research_run must be a non-empty string")
    if not isinstance(evaluation_report_id, str) or not evaluation_report_id:
        raise ValueError("manifest contracts.evaluation_report must be a non-empty string")
    if not isinstance(risk_catalog_rel, str) or not risk_catalog_rel:
        raise ValueError("manifest contracts.risk_catalog must be a non-empty string")
    if not isinstance(risk_envelope_id, str) or not risk_envelope_id:
        raise ValueError("manifest contracts.risk_envelope must be a non-empty string")
    if not isinstance(risk_check_result_id, str) or not risk_check_result_id:
        raise ValueError("manifest contracts.risk_check_result must be a non-empty string")
    if not isinstance(execution_catalog_rel, str) or not execution_catalog_rel:
        raise ValueError("manifest contracts.execution_catalog must be a non-empty string")
    if not isinstance(execution_intent_id, str) or not execution_intent_id:
        raise ValueError("manifest contracts.execution_intent must be a non-empty string")
    if not isinstance(execution_state_machine_id, str) or not execution_state_machine_id:
        raise ValueError("manifest contracts.execution_state_machine must be a non-empty string")
    if not isinstance(execution_simulation_report_id, str) or not execution_simulation_report_id:
        raise ValueError("manifest contracts.execution_simulation_report must be a non-empty string")

    catalog_path, market_data_path, market_contract = _resolve_catalog_contract(repo_root, catalog_rel, market_data_id)
    _, replay_manifest_path, replay_manifest_contract = _resolve_catalog_contract(repo_root, catalog_rel, replay_manifest_id)
    research_catalog_path, research_run_path, research_run_contract = _resolve_catalog_contract(
        repo_root, research_catalog_rel, research_run_id
    )
    _, evaluation_report_path, evaluation_report_contract = _resolve_catalog_contract(
        repo_root, research_catalog_rel, evaluation_report_id
    )
    risk_catalog_path, risk_envelope_path, risk_envelope_contract = _resolve_catalog_contract(
        repo_root, risk_catalog_rel, risk_envelope_id
    )
    _, risk_check_result_path, risk_check_result_contract = _resolve_catalog_contract(
        repo_root, risk_catalog_rel, risk_check_result_id
    )
    execution_catalog_path, execution_intent_path, execution_intent_contract = _resolve_catalog_contract(
        repo_root, execution_catalog_rel, execution_intent_id
    )
    _, execution_state_machine_path, execution_state_machine_contract = _resolve_catalog_contract(
        repo_root, execution_catalog_rel, execution_state_machine_id
    )
    _, execution_simulation_report_path, execution_simulation_report_contract = _resolve_catalog_contract(
        repo_root, execution_catalog_rel, execution_simulation_report_id
    )

    if replay_manifest_contract.get("mode") != "offline":
        raise ValueError("replay manifest contract must declare offline mode")
    if research_run_contract.get("kind") != "research-run":
        raise ValueError("research run contract kind must be research-run")
    if evaluation_report_contract.get("kind") != "evaluation-report":
        raise ValueError("evaluation report contract kind must be evaluation-report")
    if risk_envelope_contract.get("kind") != "risk-envelope":
        raise ValueError("risk envelope contract kind must be risk-envelope")
    if risk_check_result_contract.get("kind") != "risk-check-result":
        raise ValueError("risk check result contract kind must be risk-check-result")
    if execution_intent_contract.get("kind") != "execution-intent":
        raise ValueError("execution intent contract kind must be execution-intent")
    if execution_state_machine_contract.get("kind") != "execution-state-machine":
        raise ValueError("execution state machine contract kind must be execution-state-machine")
    if execution_simulation_report_contract.get("kind") != "execution-simulation-report":
        raise ValueError("execution simulation report contract kind must be execution-simulation-report")

    return ContractBundle(
        catalog_path=catalog_path,
        market_data_id=market_data_id,
        market_data_path=market_data_path,
        market_data_contract=market_contract,
        replay_manifest_id=replay_manifest_id,
        replay_manifest_path=replay_manifest_path,
        replay_manifest_contract=replay_manifest_contract,
        research_catalog_path=research_catalog_path,
        research_run_id=research_run_id,
        research_run_path=research_run_path,
        research_run_contract=research_run_contract,
        evaluation_report_id=evaluation_report_id,
        evaluation_report_path=evaluation_report_path,
        evaluation_report_contract=evaluation_report_contract,
        risk_catalog_path=risk_catalog_path,
        risk_envelope_id=risk_envelope_id,
        risk_envelope_path=risk_envelope_path,
        risk_envelope_contract=risk_envelope_contract,
        risk_check_result_id=risk_check_result_id,
        risk_check_result_path=risk_check_result_path,
        risk_check_result_contract=risk_check_result_contract,
        execution_catalog_path=execution_catalog_path,
        execution_intent_id=execution_intent_id,
        execution_intent_path=execution_intent_path,
        execution_intent_contract=execution_intent_contract,
        execution_state_machine_id=execution_state_machine_id,
        execution_state_machine_path=execution_state_machine_path,
        execution_state_machine_contract=execution_state_machine_contract,
        execution_simulation_report_id=execution_simulation_report_id,
        execution_simulation_report_path=execution_simulation_report_path,
        execution_simulation_report_contract=execution_simulation_report_contract,
    )


def _field_matches_type(value: object, expected_type: str) -> bool:
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return value is not None


def _validate_market_data_record(
    record: object, contract: dict[str, object], input_path: Path, line_number: int
) -> None:
    if not isinstance(record, dict):
        raise ValueError(f"{input_path}: line {line_number} must be a JSON object")

    common_fields = contract.get("required_common_fields")
    if not isinstance(common_fields, dict):
        raise ValueError("market data contract missing required_common_fields")

    for field_name, expected_type in common_fields.items():
        if field_name not in record:
            raise ValueError(f"{input_path}: line {line_number} missing common field {field_name}")
        if not isinstance(expected_type, str) or not _field_matches_type(record[field_name], expected_type):
            raise ValueError(f"{input_path}: line {line_number} field {field_name} has wrong type")

    event_name = record.get("event")
    event_types = contract.get("event_types")
    if not isinstance(event_name, str):
        raise ValueError(f"{input_path}: line {line_number} event must be a string")
    if not isinstance(event_types, dict) or event_name not in event_types:
        raise ValueError(f"{input_path}: line {line_number} event type not allowed: {event_name}")

    event_contract = event_types[event_name]
    if not isinstance(event_contract, dict):
        raise ValueError(f"{input_path}: line {line_number} contract entry for event {event_name} must be an object")

    required_fields = event_contract.get("required_fields")
    if not isinstance(required_fields, dict):
        raise ValueError(f"{input_path}: line {line_number} contract for event {event_name} missing required_fields")

    for field_name, expected_type in required_fields.items():
        if field_name not in record:
            raise ValueError(f"{input_path}: line {line_number} missing event field {field_name}")
        if not isinstance(expected_type, str) or not _field_matches_type(record[field_name], expected_type):
            raise ValueError(f"{input_path}: line {line_number} field {field_name} has wrong type")


def _collect_inputs(repo_root: Path, manifest: dict[str, object], contract_bundle: ContractBundle) -> list[ReplayInput]:
    inputs = manifest.get("inputs")
    if not isinstance(inputs, list) or not inputs:
        raise ValueError("manifest must contain a non-empty 'inputs' list")

    replay_contract = contract_bundle.replay_manifest_contract
    required_input_fields = replay_contract.get("required_input_fields")
    if not isinstance(required_input_fields, list) or not required_input_fields:
        raise ValueError("replay manifest contract must define required_input_fields")

    collected: list[ReplayInput] = []
    for entry in inputs:
        if not isinstance(entry, dict):
            raise ValueError("each input entry must be an object")
        for required_field in required_input_fields:
            if required_field not in entry:
                raise ValueError(f"each input entry must contain '{required_field}'")
        name = entry.get("name")
        path_value = entry.get("path")
        if not isinstance(name, str) or not name:
            raise ValueError("each input entry must contain a non-empty string 'name'")
        if not isinstance(path_value, str) or not path_value:
            raise ValueError("each input entry must contain a non-empty string 'path'")
        full_path = _resolve_repo_path(
            repo_root,
            path_value,
            must_exist=True,
            label="input file",
        )
        line_count = 0
        for line_number, raw_line in enumerate(full_path.read_text(encoding="utf-8").splitlines(), start=1):
            if not raw_line.strip():
                continue
            line_count += 1
            try:
                record = json.loads(raw_line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path_value}: line {line_number} is not valid JSON: {exc.msg}") from exc
            _validate_market_data_record(
                record,
                contract_bundle.market_data_contract,
                Path(path_value),
                line_number,
            )
        collected.append(
            ReplayInput(
                name=name,
                path=Path(path_value),
                size_bytes=full_path.stat().st_size,
                line_count=line_count,
            )
        )
    return collected


def _validate_research_context(manifest: dict[str, object], contract_bundle: ContractBundle) -> dict[str, str]:
    research = manifest.get("research")
    if not isinstance(research, dict):
        raise ValueError("manifest must contain a 'research' object")

    required_fields = contract_bundle.research_run_contract.get("required_research_fields")
    required_field_list = required_fields if isinstance(required_fields, list) else []
    if not required_field_list:
        raise ValueError("research run contract must define required_research_fields")

    validated: dict[str, str] = {}
    for field_name in required_field_list:
        value = research.get(field_name)
        if not isinstance(value, str) or not value:
            raise ValueError(f"manifest research.{field_name} must be a non-empty string")
        validated[field_name] = value

    if validated["evaluation_contract"] != contract_bundle.evaluation_report_id:
        raise ValueError("manifest research.evaluation_contract must match contracts.evaluation_report")
    return validated


def _validate_risk_context(
    manifest: dict[str, object], contract_bundle: ContractBundle
) -> dict[str, dict[str, object]]:
    risk = manifest.get("risk")
    if not isinstance(risk, dict):
        raise ValueError("manifest must contain a 'risk' object")

    replay_manifest_contract = contract_bundle.replay_manifest_contract
    required_risk_fields = replay_manifest_contract.get("required_risk_fields")
    required_risk_field_list = required_risk_fields if isinstance(required_risk_fields, list) else []
    for field_name in required_risk_field_list:
        if field_name not in risk:
            raise ValueError(f"manifest risk missing required field: {field_name}")

    envelope = risk.get("envelope")
    observed = risk.get("observed")
    if not isinstance(envelope, dict):
        raise ValueError("manifest risk.envelope must be an object")
    if not isinstance(observed, dict):
        raise ValueError("manifest risk.observed must be an object")

    metadata_fields = contract_bundle.risk_envelope_contract.get("required_metadata_fields")
    metadata_field_list = metadata_fields if isinstance(metadata_fields, list) else []
    for field_name in metadata_field_list:
        value = envelope.get(field_name)
        if not isinstance(value, str) or not value:
            raise ValueError(f"manifest risk.envelope.{field_name} must be a non-empty string")

    limit_fields = contract_bundle.risk_envelope_contract.get("required_limit_fields")
    limit_field_list = limit_fields if isinstance(limit_fields, list) else []
    for field_name in limit_field_list:
        value = envelope.get(field_name)
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ValueError(f"manifest risk.envelope.{field_name} must be numeric")
        if value < 0:
            raise ValueError(f"manifest risk.envelope.{field_name} must be non-negative")

    observed_fields = replay_manifest_contract.get("required_risk_observed_fields")
    observed_field_list = observed_fields if isinstance(observed_fields, list) else []
    for field_name in observed_field_list:
        value = observed.get(field_name)
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ValueError(f"manifest risk.observed.{field_name} must be numeric")

    return {
        "envelope": {
            field_name: envelope[field_name]
            for field_name in metadata_field_list + limit_field_list
        },
        "observed": {
            field_name: observed[field_name]
            for field_name in observed_field_list
        },
    }


def _validate_execution_context(
    manifest: dict[str, object], contract_bundle: ContractBundle
) -> dict[str, object]:
    execution = manifest.get("execution")
    if not isinstance(execution, dict):
        raise ValueError("manifest must contain an 'execution' object")

    replay_manifest_contract = contract_bundle.replay_manifest_contract
    required_execution_fields = replay_manifest_contract.get("required_execution_fields")
    required_execution_field_list = required_execution_fields if isinstance(required_execution_fields, list) else []
    for field_name in required_execution_field_list:
        if field_name not in execution:
            raise ValueError(f"manifest execution missing required field: {field_name}")

    intent = execution.get("intent")
    transition_path = execution.get("transition_path")
    if not isinstance(intent, dict):
        raise ValueError("manifest execution.intent must be an object")
    if not isinstance(transition_path, list) or not transition_path:
        raise ValueError("manifest execution.transition_path must be a non-empty list")

    required_intent_fields = contract_bundle.execution_intent_contract.get("required_fields")
    required_intent_field_list = required_intent_fields if isinstance(required_intent_fields, list) else []
    for field_name in required_intent_field_list:
        value = intent.get(field_name)
        if field_name == "quantity":
            if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
                raise ValueError("manifest execution.intent.quantity must be a positive number")
            continue
        if not isinstance(value, str) or not value:
            raise ValueError(f"manifest execution.intent.{field_name} must be a non-empty string")

    allowed_sides = contract_bundle.execution_intent_contract.get("allowed_sides")
    allowed_side_list = allowed_sides if isinstance(allowed_sides, list) else []
    if intent["side"] not in allowed_side_list:
        raise ValueError("manifest execution.intent.side is not allowed by the execution intent contract")

    validated_transition_path: list[str] = []
    for step in transition_path:
        if not isinstance(step, str) or not step:
            raise ValueError("manifest execution.transition_path entries must be non-empty strings")
        validated_transition_path.append(step)

    return {
        "intent": {
            field_name: intent[field_name]
            for field_name in required_intent_field_list
        },
        "transition_path": validated_transition_path,
    }


def _resolve_run_root(repo_root: Path, manifest: dict[str, object], replay_contract: dict[str, object], run_id: str) -> Path:
    outputs = manifest.get("outputs", {})
    if outputs and not isinstance(outputs, dict):
        raise ValueError("manifest 'outputs' must be an object when provided")

    required_output_fields = replay_contract.get("required_output_fields")
    if not isinstance(required_output_fields, list) or not required_output_fields:
        raise ValueError("replay manifest contract must define required_output_fields")
    for field_name in required_output_fields:
        if not isinstance(outputs, dict) or field_name not in outputs:
            raise ValueError(f"manifest outputs missing required field: {field_name}")

    run_root_value = outputs.get("run_root") if isinstance(outputs, dict) else None
    if not isinstance(run_root_value, str) or not run_root_value:
        return default_runs_root(repo_root) / run_id

    run_root_prefix = replay_contract.get("run_root_prefix")
    if isinstance(run_root_prefix, str) and not run_root_value.startswith(run_root_prefix):
        raise ValueError(f"manifest outputs.run_root must stay under {run_root_prefix}")

    return _resolve_repo_path(
        repo_root,
        run_root_value,
        must_exist=False,
        label="run root",
    )


def build_plan(repo_root: Path, manifest_path: Path) -> dict[str, object]:
    manifest = _load_manifest(manifest_path)
    run_id = manifest.get("run_id")
    mode = manifest.get("mode")
    contract_bundle = _resolve_contracts(repo_root, manifest)
    replay_contract = contract_bundle.replay_manifest_contract

    if not isinstance(run_id, str) or not RUN_ID_PATTERN.fullmatch(run_id):
        raise ValueError("manifest 'run_id' must be lowercase kebab-case")
    if mode != "offline":
        raise ValueError("manifest 'mode' must be exactly 'offline'")
    if replay_contract.get("mode") != mode:
        raise ValueError("manifest mode does not match replay manifest contract")

    required_top_level_fields = replay_contract.get("required_top_level_fields")
    if not isinstance(required_top_level_fields, list) or not required_top_level_fields:
        raise ValueError("replay manifest contract must define required_top_level_fields")
    for field_name in required_top_level_fields:
        if field_name not in manifest:
            raise ValueError(f"manifest missing required top-level field: {field_name}")

    inputs = _collect_inputs(repo_root, manifest, contract_bundle)
    research_context = _validate_research_context(manifest, contract_bundle)
    risk_context = _validate_risk_context(manifest, contract_bundle)
    execution_context = _validate_execution_context(manifest, contract_bundle)
    run_root = _resolve_run_root(repo_root, manifest, replay_contract, run_id)

    return {
        "ok": True,
        "runId": run_id,
        "mode": mode,
        "dataset": manifest.get("dataset", "unspecified"),
        "manifestPath": str(manifest_path),
        "createdAt": datetime.now(UTC).isoformat(),
        "contracts": {
            "catalog": str(contract_bundle.catalog_path),
            "marketData": {
                "id": contract_bundle.market_data_id,
                "path": str(contract_bundle.market_data_path),
            },
            "replayManifest": {
                "id": contract_bundle.replay_manifest_id,
                "path": str(contract_bundle.replay_manifest_path),
            },
            "researchCatalog": str(contract_bundle.research_catalog_path),
            "researchRun": {
                "id": contract_bundle.research_run_id,
                "path": str(contract_bundle.research_run_path),
            },
            "evaluationReport": {
                "id": contract_bundle.evaluation_report_id,
                "path": str(contract_bundle.evaluation_report_path),
            },
            "riskCatalog": str(contract_bundle.risk_catalog_path),
            "riskEnvelope": {
                "id": contract_bundle.risk_envelope_id,
                "path": str(contract_bundle.risk_envelope_path),
            },
            "riskCheckResult": {
                "id": contract_bundle.risk_check_result_id,
                "path": str(contract_bundle.risk_check_result_path),
            },
            "executionCatalog": str(contract_bundle.execution_catalog_path),
            "executionIntent": {
                "id": contract_bundle.execution_intent_id,
                "path": str(contract_bundle.execution_intent_path),
            },
            "executionStateMachine": {
                "id": contract_bundle.execution_state_machine_id,
                "path": str(contract_bundle.execution_state_machine_path),
            },
            "executionSimulationReport": {
                "id": contract_bundle.execution_simulation_report_id,
                "path": str(contract_bundle.execution_simulation_report_path),
            },
        },
        "research": research_context,
        "risk": risk_context,
        "execution": execution_context,
        "inputs": [
            {
                "name": replay_input.name,
                "path": str(replay_input.path),
                "sizeBytes": replay_input.size_bytes,
                "lineCount": replay_input.line_count,
            }
            for replay_input in inputs
        ],
        "runRoot": str(run_root),
        "networkAccess": False,
        "notes": [
            "Offline replay only.",
            "No venue connectivity.",
            "No paper-trading or live-trading control.",
            f"Validated against {contract_bundle.market_data_id} and {contract_bundle.replay_manifest_id}.",
            f"Research boundary anchored to {contract_bundle.research_run_id} and {contract_bundle.evaluation_report_id}.",
            f"Risk boundary anchored to {contract_bundle.risk_envelope_id} and {contract_bundle.risk_check_result_id}.",
            f"Execution boundary anchored to {contract_bundle.execution_intent_id}, {contract_bundle.execution_state_machine_id}, and {contract_bundle.execution_simulation_report_id}.",
        ],
    }


def _summarize_inputs(repo_root: Path, plan_inputs: list[dict[str, object]]) -> dict[str, object]:
    event_count = 0
    trade_event_count = 0
    book_snapshot_count = 0
    symbols: set[str] = set()
    first_event_ts: str | None = None
    last_event_ts: str | None = None

    for plan_input in plan_inputs:
        input_path_value = plan_input.get("path")
        if not isinstance(input_path_value, str) or not input_path_value:
            raise ValueError("plan inputs must contain non-empty string paths")

        input_path = _resolve_repo_path(
            repo_root,
            input_path_value,
            must_exist=True,
            label="input file",
        )
        for raw_line in input_path.read_text(encoding="utf-8").splitlines():
            if not raw_line.strip():
                continue
            record = json.loads(raw_line)
            event_count += 1
            event_name = record.get("event")
            if event_name == "trade":
                trade_event_count += 1
            elif event_name == "book_snapshot":
                book_snapshot_count += 1

            symbol = record.get("symbol")
            if isinstance(symbol, str) and symbol:
                symbols.add(symbol)

            ts = record.get("ts")
            if isinstance(ts, str) and ts:
                if first_event_ts is None or ts < first_event_ts:
                    first_event_ts = ts
                if last_event_ts is None or ts > last_event_ts:
                    last_event_ts = ts

    return {
        "event_count": event_count,
        "input_count": len(plan_inputs),
        "trade_event_count": trade_event_count,
        "book_snapshot_count": book_snapshot_count,
        "symbol_count": len(symbols),
        "first_event_ts": first_event_ts,
        "last_event_ts": last_event_ts,
    }


def _validate_generated_research_run(research_run: dict[str, object], contract: dict[str, object]) -> None:
    if research_run.get("contractId") != contract.get("contract_id"):
        raise ValueError("generated research-run artifact contractId does not match the bound research contract")

    required_fields = contract.get("required_run_fields")
    required_field_list = required_fields if isinstance(required_fields, list) else []
    for field_name in required_field_list:
        if field_name not in research_run:
            raise ValueError(f"generated research-run artifact missing required field: {field_name}")

    summary = research_run.get("summary")
    if not isinstance(summary, dict):
        raise ValueError("generated research-run artifact must contain a summary object")

    required_summary_fields = contract.get("required_summary_fields")
    required_summary_list = required_summary_fields if isinstance(required_summary_fields, list) else []
    for field_name in required_summary_list:
        if field_name not in summary:
            raise ValueError(f"generated research-run artifact summary missing required field: {field_name}")


def _validate_generated_evaluation_report(report: dict[str, object], contract: dict[str, object]) -> None:
    if report.get("contractId") != contract.get("contract_id"):
        raise ValueError("generated evaluation-report artifact contractId does not match the bound evaluation contract")

    required_fields = contract.get("required_fields")
    required_field_list = required_fields if isinstance(required_fields, list) else []
    for field_name in required_field_list:
        if field_name not in report:
            raise ValueError(f"generated evaluation report missing required field: {field_name}")

    statuses = contract.get("allowed_statuses")
    status_list = statuses if isinstance(statuses, list) else []
    if report.get("status") not in status_list:
        raise ValueError("generated evaluation report status is not allowed by the evaluation contract")

    metrics = report.get("metrics")
    if not isinstance(metrics, dict):
        raise ValueError("generated evaluation report must contain a metrics object")

    required_metrics = contract.get("required_metrics")
    required_metric_list = required_metrics if isinstance(required_metrics, list) else []
    for field_name in required_metric_list:
        if field_name not in metrics:
            raise ValueError(f"generated evaluation report metrics missing required field: {field_name}")


def _evaluate_risk_with_service(repo_root: Path, run_root: Path) -> dict[str, object]:
    service_path = repo_root / "services" / "risk-policy-evaluator" / "run.sh"
    completed = subprocess.run(
        [str(service_path), "evaluate", str(run_root), "--repo-root", str(repo_root), "--json"],
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode not in (0, 2):
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise ValueError(f"risk-policy-evaluator failed: {detail}")

    try:
        result = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise ValueError(f"risk-policy-evaluator returned invalid JSON: {exc.msg}") from exc

    if completed.returncode == 2 and result.get("result") != "fail":
        raise ValueError("risk-policy-evaluator exited with failure but did not return a fail result")
    return result


class RiskPolicyRejectedError(ValueError):
    pass


class ExecutionSimulationRejectedError(ValueError):
    pass


def _simulate_execution_with_service(repo_root: Path, run_root: Path) -> dict[str, object]:
    service_path = repo_root / "services" / "execution-simulator" / "run.sh"
    completed = subprocess.run(
        [str(service_path), "simulate", str(run_root), "--repo-root", str(repo_root), "--json"],
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode not in (0, 2):
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise ValueError(f"execution-simulator failed: {detail}")

    try:
        result = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise ValueError(f"execution-simulator returned invalid JSON: {exc.msg}") from exc

    if completed.returncode == 2 and result.get("final_state") != "rejected":
        raise ValueError("execution-simulator exited with failure but did not return a rejected state")
    return result


def _prepare_writable_run_root(run_root: Path, *, replace: bool) -> None:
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


def prepare_run(repo_root: Path, manifest_path: Path, *, replace: bool = False) -> dict[str, object]:
    plan = build_plan(repo_root, manifest_path)
    run_root = Path(plan["runRoot"])
    _prepare_writable_run_root(run_root, replace=replace)

    plan_path = run_root / "plan.json"
    status_path = run_root / "status.json"
    evaluation_template_path = run_root / "evaluation-template.json"

    _write_json(plan_path, plan)
    _write_json(
        status_path,
        {
            "runId": plan["runId"],
            "state": "planned",
            "mode": "offline",
            "networkAccess": False,
            "updatedAt": datetime.now(UTC).isoformat(),
        },
    )
    _write_json(
        evaluation_template_path,
        {
            "contractId": plan["contracts"]["evaluationReport"]["id"],
            "run_id": plan["runId"],
            "status": "planned",
            "metrics": {
                "event_count": sum(int(entry["lineCount"]) for entry in plan["inputs"]),
                "input_count": len(plan["inputs"]),
            },
            "notes": [
                "Offline replay evaluation template generated during preparation."
            ],
        },
    )

    return {
        "ok": True,
        "runRoot": str(run_root),
        "planPath": str(plan_path),
        "statusPath": str(status_path),
        "evaluationTemplatePath": str(evaluation_template_path),
        "plan": plan,
    }


def execute_run(repo_root: Path, manifest_path: Path, *, replace: bool = False) -> dict[str, object]:
    manifest = _load_manifest(manifest_path)
    contract_bundle = _resolve_contracts(repo_root, manifest)
    prepared = prepare_run(repo_root, manifest_path, replace=replace)
    plan = prepared["plan"]
    run_root = Path(plan["runRoot"])

    plan_path = run_root / "plan.json"
    status_path = run_root / "status.json"
    evaluation_template_path = run_root / "evaluation-template.json"
    research_run_path = run_root / "research-run.json"
    risk_check_result_path = run_root / "risk-check-result.json"
    execution_simulation_report_path = run_root / "execution-simulation-report.json"
    evaluation_report_path = run_root / "evaluation-report.json"
    written_artifacts = [
        plan_path.name,
        status_path.name,
        evaluation_template_path.name,
    ]

    _write_json(
        status_path,
        {
            "runId": plan["runId"],
            "state": "running",
            "mode": "offline",
            "networkAccess": False,
            "updatedAt": datetime.now(UTC).isoformat(),
        },
    )

    try:
        summary = _summarize_inputs(repo_root, plan["inputs"])
        research_run = {
            "contractId": plan["contracts"]["researchRun"]["id"],
            "run_id": plan["runId"],
            "dataset": plan["dataset"],
            "research": plan["research"],
            "summary": summary,
            "notes": [
                "Offline research execution completed without network access.",
                "No venue or paper-trading behavior was invoked.",
            ],
        }
        _validate_generated_research_run(research_run, contract_bundle.research_run_contract)
        _write_json(research_run_path, research_run)
        written_artifacts.append(research_run_path.name)

        risk_result = _evaluate_risk_with_service(repo_root, run_root)
        if Path(risk_result["resultPath"]) != risk_check_result_path:
            raise ValueError("risk-policy-evaluator returned an unexpected result path")
        written_artifacts.append(risk_check_result_path.name)
        if risk_result.get("result") != "pass":
            _write_json(
                status_path,
                {
                    "runId": plan["runId"],
                    "state": "invalidated",
                    "mode": "offline",
                    "networkAccess": False,
                    "failureReason": "risk-policy-rejected",
                    "updatedAt": datetime.now(UTC).isoformat(),
                    "artifacts": written_artifacts,
                },
            )
            raise RiskPolicyRejectedError("risk policy rejected offline run")

        execution_result = _simulate_execution_with_service(repo_root, run_root)
        if Path(execution_result["resultPath"]) != execution_simulation_report_path:
            raise ValueError("execution-simulator returned an unexpected result path")
        written_artifacts.append(execution_simulation_report_path.name)
        if execution_result.get("final_state") != "simulated":
            _write_json(
                status_path,
                {
                    "runId": plan["runId"],
                    "state": "invalidated",
                    "mode": "offline",
                    "networkAccess": False,
                    "failureReason": "execution-simulation-rejected",
                    "updatedAt": datetime.now(UTC).isoformat(),
                    "artifacts": written_artifacts,
                },
            )
            raise ExecutionSimulationRejectedError("execution simulation rejected offline run")

        evaluation_report = {
            "contractId": plan["contracts"]["evaluationReport"]["id"],
            "run_id": plan["runId"],
            "status": "complete",
            "metrics": {
                "event_count": summary["event_count"],
                "input_count": summary["input_count"],
                "trade_event_count": summary["trade_event_count"],
                "book_snapshot_count": summary["book_snapshot_count"],
                "symbol_count": summary["symbol_count"],
            },
            "notes": [
                "Offline replay execution completed successfully.",
                f"Hypothesis: {plan['research']['hypothesis_id']}",
            ],
        }
        _validate_generated_evaluation_report(
            evaluation_report, contract_bundle.evaluation_report_contract
        )
        _write_json(evaluation_report_path, evaluation_report)
        written_artifacts.append(evaluation_report_path.name)
        _write_json(
            status_path,
            {
                "runId": plan["runId"],
                "state": "complete",
                "mode": "offline",
                "networkAccess": False,
                "updatedAt": datetime.now(UTC).isoformat(),
                "artifacts": written_artifacts,
            },
        )
    except (RiskPolicyRejectedError, ExecutionSimulationRejectedError):
        raise
    except Exception:
        _write_json(
            status_path,
            {
                "runId": plan["runId"],
                "state": "invalidated",
                "mode": "offline",
                "networkAccess": False,
                "updatedAt": datetime.now(UTC).isoformat(),
            },
        )
        raise

    return {
        "ok": True,
        "runRoot": str(run_root),
        "planPath": str(plan_path),
        "statusPath": str(status_path),
        "evaluationTemplatePath": str(evaluation_template_path),
        "researchRunPath": str(research_run_path),
        "riskCheckResultPath": str(risk_check_result_path),
        "executionSimulationReportPath": str(execution_simulation_report_path),
        "evaluationReportPath": str(evaluation_report_path),
        "plan": plan,
    }
