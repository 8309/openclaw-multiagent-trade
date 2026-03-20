from __future__ import annotations

import argparse
import json
from pathlib import Path

from .validator import default_repo_root, validate_repository


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="contract-validation")
    subparsers = parser.add_subparsers(dest="command", required=True)

    check = subparsers.add_parser("check", help="validate repository contracts and boundaries")
    check.add_argument("--repo-root", type=Path, default=default_repo_root())
    check.add_argument("--json", action="store_true", help="emit JSON output")

    summary = subparsers.add_parser("summary", help="show a short validation summary")
    summary.add_argument("--repo-root", type=Path, default=default_repo_root())
    summary.add_argument("--json", action="store_true", help="emit JSON output")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    result = validate_repository(args.repo_root.resolve())

    if args.json:
        print(json.dumps(result, indent=2))
    elif args.command == "summary":
        print(f"repo root: {result['repoRoot']}")
        print(f"packages: {result['counts']['packages']}")
        print(f"services: {result['counts']['services']}")
        print(f"docs entries: {result['counts']['docs']}")
        print(f"tests entries: {result['counts']['tests']}")
        print(f"checked rules: {result['checked']}")
        print(f"status: {'OK' if result['ok'] else 'FAIL'}")
    else:
        if result["ok"]:
            print("CONTRACT_VALIDATION_OK")
        else:
            print("CONTRACT_VALIDATION_FAIL")
            for failed in result["failed"]:
                print(f"- {failed['name']}: {failed['detail']}")

    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
