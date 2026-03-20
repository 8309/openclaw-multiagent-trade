from __future__ import annotations

import argparse
import json
from pathlib import Path

from .runner import default_repo_root, run_backtest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="backtest-runner")
    subparsers = parser.add_subparsers(dest="command", required=True)

    backtest = subparsers.add_parser("run", help="run a trade-driven historical backtest")
    backtest.add_argument("manifest", type=Path)
    backtest.add_argument("--repo-root", type=Path, default=default_repo_root())
    backtest.add_argument("--replace", action="store_true")
    backtest.add_argument("--json", action="store_true")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    result = run_backtest(
        repo_root=args.repo_root.resolve(),
        manifest_path=args.manifest.resolve(),
        replace=args.replace,
    )
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("BACKTEST_RUNNER_OK")
        print(f"run root: {result['runRoot']}")
        print(f"report: {result['backtestReportPath']}")
        print(f"pnl: {result['paperPnlReportPath']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
