from __future__ import annotations

import argparse
import json
from pathlib import Path

from .runner import build_plan, default_repo_root, execute_run, prepare_run


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="replay-runner")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_manifest = subparsers.add_parser("validate-manifest", help="validate an offline replay manifest")
    validate_manifest.add_argument("manifest", type=Path)
    validate_manifest.add_argument("--repo-root", type=Path, default=default_repo_root())
    validate_manifest.add_argument("--json", action="store_true")

    plan = subparsers.add_parser("plan", help="build a replay plan without writing run artifacts")
    plan.add_argument("manifest", type=Path)
    plan.add_argument("--repo-root", type=Path, default=default_repo_root())
    plan.add_argument("--json", action="store_true")

    prepare = subparsers.add_parser("prepare", help="write a local replay plan and status file")
    prepare.add_argument("manifest", type=Path)
    prepare.add_argument("--repo-root", type=Path, default=default_repo_root())
    prepare.add_argument("--replace", action="store_true")
    prepare.add_argument("--json", action="store_true")

    execute = subparsers.add_parser("execute", help="execute an offline replay run and write approved artifacts")
    execute.add_argument("manifest", type=Path)
    execute.add_argument("--repo-root", type=Path, default=default_repo_root())
    execute.add_argument("--replace", action="store_true")
    execute.add_argument("--json", action="store_true")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    manifest_path = args.manifest.resolve()
    repo_root = args.repo_root.resolve()

    if args.command == "execute":
        result = execute_run(repo_root, manifest_path, replace=args.replace)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print("REPLAY_RUNNER_EXECUTED")
            print(f"run root: {result['runRoot']}")
            print(f"plan: {result['planPath']}")
            print(f"status: {result['statusPath']}")
            print(f"research run: {result['researchRunPath']}")
            print(f"risk check result: {result['riskCheckResultPath']}")
            print(f"execution simulation report: {result['executionSimulationReportPath']}")
            print(f"evaluation report: {result['evaluationReportPath']}")
        return 0

    if args.command == "prepare":
        result = prepare_run(repo_root, manifest_path, replace=args.replace)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print("REPLAY_RUNNER_PREPARED")
            print(f"run root: {result['runRoot']}")
            print(f"plan: {result['planPath']}")
            print(f"status: {result['statusPath']}")
            print(f"evaluation template: {result['evaluationTemplatePath']}")
        return 0

    plan = build_plan(repo_root, manifest_path)
    if args.json:
        print(json.dumps(plan, indent=2))
    else:
        label = "REPLAY_MANIFEST_OK" if args.command == "validate-manifest" else "REPLAY_PLAN_OK"
        print(label)
        print(f"run id: {plan['runId']}")
        print(f"mode: {plan['mode']}")
        print(f"inputs: {len(plan['inputs'])}")
        print(f"run root: {plan['runRoot']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
