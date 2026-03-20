from __future__ import annotations

import argparse
import json
from pathlib import Path

from .evaluator import default_repo_root, evaluate_run_root


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="risk-policy-evaluator")
    subparsers = parser.add_subparsers(dest="command", required=True)

    evaluate = subparsers.add_parser("evaluate", help="evaluate a prepared offline run against the bound risk envelope")
    evaluate.add_argument("run_root", type=Path)
    evaluate.add_argument("--repo-root", type=Path, default=default_repo_root())
    evaluate.add_argument("--json", action="store_true")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "evaluate":
        result = evaluate_run_root(args.repo_root.resolve(), args.run_root)
        if args.json:
            print(json.dumps(result, indent=2))
        elif result["result"] == "pass":
            print("RISK_POLICY_EVALUATED")
            print(f"run root: {result['runRoot']}")
            print(f"result: {result['result']}")
            print(f"artifact: {result['resultPath']}")
        else:
            print("RISK_POLICY_REJECTED")
            print(f"run root: {result['runRoot']}")
            print(f"result: {result['result']}")
            print(f"artifact: {result['resultPath']}")
        return 0 if result["result"] == "pass" else 2

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
