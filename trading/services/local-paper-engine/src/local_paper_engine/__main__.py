from __future__ import annotations

import argparse
import json
from pathlib import Path

from .engine import default_repo_root, run_live_session, run_paper_session


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="local-paper-engine")
    subparsers = parser.add_subparsers(dest="command", required=True)

    simulate = subparsers.add_parser("simulate", help="simulate a local paper session from a capture bundle")
    simulate.add_argument("strategy", type=Path)
    simulate.add_argument("capture", type=Path)
    simulate.add_argument("--session-id", required=True)
    simulate.add_argument("--repo-root", type=Path, default=default_repo_root())
    simulate.add_argument("--replace", action="store_true")
    simulate.add_argument("--json", action="store_true")

    live = subparsers.add_parser("live", help="capture public live data and simulate a bounded local paper session")
    live.add_argument("strategy", type=Path)
    live.add_argument("--session-id", required=True)
    live.add_argument("--seconds", type=int, default=10)
    live.add_argument("--repo-root", type=Path, default=default_repo_root())
    live.add_argument("--replace", action="store_true")
    live.add_argument("--json", action="store_true")
    return parser


def _emit(result: dict[str, object], *, as_json: bool) -> None:
    if as_json:
        print(json.dumps(result, indent=2))
    else:
        print("LOCAL_PAPER_ENGINE_OK")
        print(f"session root: {result['sessionRoot']}")
        print(f"status: {result['statusPath']}")
        print(f"pnl: {result['paperPnlReportPath']}")


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "live":
        result = run_live_session(
            repo_root=args.repo_root.resolve(),
            strategy_path=args.strategy.resolve(),
            session_id=args.session_id,
            seconds=args.seconds,
            replace=args.replace,
        )
        _emit(result, as_json=args.json)
        return 0

    result = run_paper_session(
        repo_root=args.repo_root.resolve(),
        strategy_path=args.strategy.resolve(),
        capture_ref=args.capture.resolve(),
        session_id=args.session_id,
        replace=args.replace,
    )
    _emit(result, as_json=args.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
