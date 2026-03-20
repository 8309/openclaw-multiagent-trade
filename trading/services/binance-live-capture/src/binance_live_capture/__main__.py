from __future__ import annotations

import argparse
import json
from pathlib import Path

from .capture import capture_fixture, capture_live, default_repo_root, record_loop


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="binance-live-capture")
    subparsers = parser.add_subparsers(dest="command", required=True)

    live = subparsers.add_parser("capture-live", help="capture public live Binance market data")
    live.add_argument("symbol")
    live.add_argument("--capture-id", required=True)
    live.add_argument("--seconds", type=int, default=10)
    live.add_argument("--repo-root", type=Path, default=default_repo_root())
    live.add_argument("--rest-base-url", default="https://fapi.binance.com")
    live.add_argument("--ws-base-url", default="wss://fstream.binance.com/stream")
    live.add_argument("--replace", action="store_true")
    live.add_argument("--json", action="store_true")

    fixture = subparsers.add_parser("capture-fixture", help="build a deterministic capture bundle from a fixture")
    fixture.add_argument("fixture", type=Path)
    fixture.add_argument("--capture-id", required=True)
    fixture.add_argument("--repo-root", type=Path, default=default_repo_root())
    fixture.add_argument("--replace", action="store_true")
    fixture.add_argument("--json", action="store_true")

    recorder = subparsers.add_parser("record-loop", help="continuously record bounded capture chunks")
    recorder.add_argument("symbol")
    recorder.add_argument("--chunk-seconds", type=int, default=300)
    recorder.add_argument("--sleep-seconds", type=int, default=5)
    recorder.add_argument("--repo-root", type=Path, default=default_repo_root())
    recorder.add_argument("--rest-base-url", default="https://fapi.binance.com")
    recorder.add_argument("--ws-base-url", default="wss://fstream.binance.com/stream")
    recorder.add_argument("--fixture", type=Path)
    recorder.add_argument("--max-chunks", type=int)
    recorder.add_argument("--capture-prefix")
    recorder.add_argument("--json", action="store_true")
    return parser


def _emit(result: dict[str, object], *, as_json: bool) -> None:
    if as_json:
        print(json.dumps(result, indent=2))
    else:
        print("BINANCE_LIVE_CAPTURE_OK")
        print(f"capture root: {result['captureRoot']}")
        print(f"session: {result['captureSessionPath']}")
        print(f"normalized events: {result['normalizedEventsPath']}")


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "capture-live":
        result = capture_live(
            repo_root=args.repo_root.resolve(),
            symbol=args.symbol,
            capture_id=args.capture_id,
            seconds=args.seconds,
            rest_base_url=args.rest_base_url,
            ws_base_url=args.ws_base_url,
            replace=args.replace,
        )
        _emit(result, as_json=args.json)
        return 0

    if args.command == "record-loop":
        result = record_loop(
            repo_root=args.repo_root.resolve(),
            symbol=args.symbol,
            chunk_seconds=args.chunk_seconds,
            sleep_seconds=args.sleep_seconds,
            rest_base_url=args.rest_base_url,
            ws_base_url=args.ws_base_url,
            fixture_path=args.fixture.resolve() if args.fixture else None,
            max_chunks=args.max_chunks,
            capture_prefix=args.capture_prefix,
        )
        _emit(result, as_json=args.json)
        return 0

    result = capture_fixture(
        repo_root=args.repo_root.resolve(),
        fixture_path=args.fixture.resolve(),
        capture_id=args.capture_id,
        replace=args.replace,
    )
    _emit(result, as_json=args.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
