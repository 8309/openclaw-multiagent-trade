#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MAMBA_BIN="${MAMBA_BIN:-$HOME/.local/bin/micromamba}"
MAMBA_ROOT="${MAMBA_ROOT:-$HOME/.local/share/micromamba}"
ENV_NAME="${ENV_NAME:-crypto-trade-env}"
ENV_FILE="${ENV_FILE:-$REPO_ROOT/environment.trade.yml}"

mkdir -p "$HOME/.local/bin" "$HOME/.local/share"

if [[ ! -x "${MAMBA_BIN}" ]]; then
  echo "[info] Installing micromamba for the trade VM."
  tmpdir="$(mktemp -d)"
  trap 'rm -rf "${tmpdir}"' EXIT
  curl -fLs https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xvj -C "${tmpdir}" bin/micromamba
  install -m 0755 "${tmpdir}/bin/micromamba" "${MAMBA_BIN}"
fi

if ! grep -q 'MAMBA_ROOT_PREFIX=.*/.local/share/micromamba' "$HOME/.bashrc" 2>/dev/null; then
  cat >> "$HOME/.bashrc" <<'EOF'
export MAMBA_ROOT_PREFIX="$HOME/.local/share/micromamba"
eval "$("$HOME/.local/bin/micromamba" shell hook --shell bash)"
EOF
fi

cat > "$HOME/.mambarc" <<EOF
root_prefix: ${MAMBA_ROOT}
EOF

export MAMBA_ROOT_PREFIX="${MAMBA_ROOT}"
eval "$("${MAMBA_BIN}" shell hook --shell bash)"

if [[ ! -f "${ENV_FILE}" ]]; then
  echo "[error] Missing environment file: ${ENV_FILE}" >&2
  exit 1
fi

if ! "${MAMBA_BIN}" env list | grep -qE "(^|[[:space:]])${ENV_NAME}([[:space:]]|$)"; then
  "${MAMBA_BIN}" create -y -f "${ENV_FILE}"
fi

cat > "$HOME/.local/bin/crypto-trade-shell" <<'EOF'
#!/usr/bin/env bash
export MAMBA_ROOT_PREFIX="$HOME/.local/share/micromamba"
exec "$HOME/.local/bin/micromamba" run -n crypto-trade-env bash "$@"
EOF
chmod +x "$HOME/.local/bin/crypto-trade-shell"

"${MAMBA_BIN}" run -n "${ENV_NAME}" bash -lc "cd '${REPO_ROOT}' && make docs-check contract-validate service-contract-validate replay-runner-validate replay-runner-prepare"

cat <<EOF

[done]
- Trade micromamba root: ${MAMBA_ROOT}
- Trade environment: ${ENV_NAME}
- Environment file: ${ENV_FILE}
- Repo and service skeleton checks passed under the trade environment

[next-step]
- Verify with:
    ${MAMBA_BIN} run -n ${ENV_NAME} python --version
    ${MAMBA_BIN} run -n ${ENV_NAME} bash -lc 'cd ${REPO_ROOT} && make docs-check contract-validate service-contract-validate replay-runner-validate replay-runner-prepare'
- Open a shell inside the env with:
    ~/.local/bin/crypto-trade-shell
EOF
