from __future__ import annotations

import argparse
import json
from pathlib import Path

from .simulator import default_repo_root, simulate_run_root


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="execution-simulator")
    subparsers = parser.add_subparsers(dest="command", required=True)

    simulate = subparsers.add_parser("simulate", help="simulate deterministic execution for a prepared offline run")
    simulate.add_argument("run_root", type=Path)
    simulate.add_argument("--repo-root", type=Path, default=default_repo_root())
    simulate.add_argument("--json", action="store_true")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "simulate":
        result = simulate_run_root(args.repo_root.resolve(), args.run_root)
        if args.json:
            print(json.dumps(result, indent=2))
        elif result["final_state"] == "simulated":
            print("EXECUTION_SIMULATED")
            print(f"run root: {result['runRoot']}")
            print(f"final state: {result['final_state']}")
            print(f"artifact: {result['resultPath']}")
        else:
            print("EXECUTION_SIMULATION_REJECTED")
            print(f"run root: {result['runRoot']}")
            print(f"final state: {result['final_state']}")
            print(f"artifact: {result['resultPath']}")
        return 0 if result["final_state"] == "simulated" else 2

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
