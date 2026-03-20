# Scripts

Local helper scripts for Phase 1 repository checks and VM-local bootstrap.

- `check-docs.sh`: validate required boundary and review docs
- `check-contracts.sh`: validate required package/service contract paths
- `bootstrap-trade-vm.sh`: create the trade VM micromamba environment and run the initial repo checks
- `verify-trade-vm.sh`: verify the trade VM environment and rerun the baseline repo checks
- service CLIs live under `services/contract-validation/` and `services/replay-runner/`
