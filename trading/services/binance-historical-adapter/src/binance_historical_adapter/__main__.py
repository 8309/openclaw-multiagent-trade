from __future__ import annotations

import argparse
import json
from pathlib import Path

from .adapter import default_repo_root, sync_public_aggtrades


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="binance-historical-adapter")
    subparsers = parser.add_subparsers(dest="command", required=True)

    sync = subparsers.add_parser("sync", help="download and normalize public Binance aggTrade data")
    sync.add_argument("symbol")
    sync.add_argument("start")
    sync.add_argument("end")
    sync.add_argument("--repo-root", type=Path, default=default_repo_root())
    sync.add_argument(
        "--base-url",
        default="https://data.binance.vision/data/futures/um/daily/aggTrades",
    )
    sync.add_argument("--replace", action="store_true")
    sync.add_argument("--json", action="store_true")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    result = sync_public_aggtrades(
        repo_root=args.repo_root.resolve(),
        symbol=args.symbol,
        start_date=args.start,
        end_date=args.end,
        base_url=args.base_url,
        replace=args.replace,
    )
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("BINANCE_HISTORICAL_SYNC_OK")
        print(f"dataset root: {result['datasetRoot']}")
        print(f"manifest: {result['datasetManifestPath']}")
        print(f"normalized events: {result['normalizedEventsPath']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
