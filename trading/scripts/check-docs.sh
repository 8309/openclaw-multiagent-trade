#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

grep -Fq 'No live exchange credentials in repository files, examples, configs, or docs.' "${REPO_ROOT}/README.md"
grep -Fq 'No live exchange credentials in repository files, examples, configs, or docs.' "${REPO_ROOT}/docs/boundaries/prohibited-scope.md"
grep -Fq 'No live-money order placement.' "${REPO_ROOT}/README.md"
grep -Fq 'No live-money venue trading.' "${REPO_ROOT}/README.md"
grep -Fq 'Public Binance market-data connectivity is allowed for keyless backtesting, capture, and local paper trading.' "${REPO_ROOT}/README.md"
grep -Fq 'No keyed exchange endpoints in the default keyless mode.' "${REPO_ROOT}/README.md"
grep -Fq 'No public infrastructure deployment.' "${REPO_ROOT}/README.md"
grep -Fq 'No discretionary LLM-controlled trading loop.' "${REPO_ROOT}/README.md"
grep -Fq 'No live-money order placement.' "${REPO_ROOT}/docs/boundaries/prohibited-scope.md"
grep -Fq 'No live-money venue trading.' "${REPO_ROOT}/docs/boundaries/prohibited-scope.md"
grep -Fq 'Public Binance market-data connectivity is allowed for keyless backtesting, capture, and local paper trading.' "${REPO_ROOT}/docs/boundaries/prohibited-scope.md"
test -f "${REPO_ROOT}/docs/architecture/component-map.md"
test -f "${REPO_ROOT}/docs/review/inspector-review-artifacts.md"
