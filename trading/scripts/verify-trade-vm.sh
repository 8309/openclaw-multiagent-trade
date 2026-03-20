#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MAMBA_BIN="${MAMBA_BIN:-$HOME/.local/bin/micromamba}"
MAMBA_ROOT="${MAMBA_ROOT:-$HOME/.local/share/micromamba}"
ENV_NAME="${ENV_NAME:-crypto-trade-env}"

export MAMBA_ROOT_PREFIX="${MAMBA_ROOT}"

"${MAMBA_BIN}" run -n "${ENV_NAME}" python --version
"${MAMBA_BIN}" run -n "${ENV_NAME}" git --version
"${MAMBA_BIN}" run -n "${ENV_NAME}" jq --version
"${MAMBA_BIN}" run -n "${ENV_NAME}" rg --version | head -n 1
"${MAMBA_BIN}" run -n "${ENV_NAME}" make --version | head -n 1
"${MAMBA_BIN}" run -n "${ENV_NAME}" bash -lc "cd '${REPO_ROOT}' && make phase3-vm-verify"

cat <<EOF

[done]
- Trade environment verified: ${ENV_NAME}
- Repo and Phase 3 keyless VM checks passed at: ${REPO_ROOT}
EOF
