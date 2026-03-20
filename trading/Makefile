.PHONY: lint format-check docs-check contract-validate service-contract-validate replay-runner-validate replay-runner-prepare replay-runner-execute replay-runner-execute-stress risk-policy-evaluate execution-simulate phase2-vm-verify binance-historical-sync-sample backtest-run live-capture-fixture local-paper-simulate phase3-vm-verify test-replay-runtime test-replay-guardrails test-risk-runtime test-risk-guardrails test-execution-runtime test-execution-guardrails test-stress-runtime test-historical-runtime test-historical-guardrails test-backtest-runtime test-backtest-guardrails test-live-capture-runtime test-live-capture-guardrails test-live-recorder-runtime test-live-recorder-guardrails test-paper-runtime test-paper-guardrails

lint:
	@echo "Phase 1 lint placeholder: repository naming and shell syntax checks belong here."

format-check:
	@echo "Phase 1 format-check placeholder: formatting verification belongs here."

docs-check:
	@bash ./scripts/check-docs.sh

contract-validate:
	@bash ./scripts/check-contracts.sh

service-contract-validate:
	@./services/contract-validation/run.sh check

replay-runner-validate:
	@./services/replay-runner/run.sh validate-manifest ./fixtures/replay-runner/sample-run/manifest.json

replay-runner-prepare:
	@./services/replay-runner/run.sh prepare ./fixtures/replay-runner/sample-run/manifest.json --replace

replay-runner-execute:
	@./services/replay-runner/run.sh execute ./fixtures/replay-runner/sample-run/manifest.json --replace

replay-runner-execute-stress:
	@./services/replay-runner/run.sh execute ./fixtures/replay-runner/stress-run/manifest.json --replace

risk-policy-evaluate:
	@./services/replay-runner/run.sh prepare ./fixtures/replay-runner/sample-run/manifest.json --replace >/dev/null
	@./services/risk-policy-evaluator/run.sh evaluate ./services/replay-runner/runs/sample-run

execution-simulate:
	@./services/replay-runner/run.sh prepare ./fixtures/replay-runner/sample-run/manifest.json --replace >/dev/null
	@./services/risk-policy-evaluator/run.sh evaluate ./services/replay-runner/runs/sample-run >/dev/null
	@./services/execution-simulator/run.sh simulate ./services/replay-runner/runs/sample-run

phase2-vm-verify:
	@bash ./scripts/check-docs.sh
	@bash ./scripts/check-contracts.sh
	@./services/contract-validation/run.sh check
	@./services/replay-runner/run.sh validate-manifest ./fixtures/replay-runner/sample-run/manifest.json
	@./services/replay-runner/run.sh prepare ./fixtures/replay-runner/sample-run/manifest.json --replace >/dev/null
	@./services/replay-runner/run.sh execute ./fixtures/replay-runner/sample-run/manifest.json --replace >/dev/null
	@./services/risk-policy-evaluator/run.sh evaluate ./services/replay-runner/runs/sample-run >/dev/null
	@./services/execution-simulator/run.sh simulate ./services/replay-runner/runs/sample-run >/dev/null
	@./services/replay-runner/run.sh execute ./fixtures/replay-runner/stress-run/manifest.json --replace >/dev/null
	@bash ./tests/runtime/test_replay_runner_execute.sh
	@bash ./tests/guardrails/test_replay_runner_guardrails.sh
	@bash ./tests/runtime/test_risk_policy_evaluator.sh
	@bash ./tests/guardrails/test_risk_policy_evaluator_guardrails.sh
	@bash ./tests/runtime/test_execution_simulator.sh
	@bash ./tests/guardrails/test_execution_simulator_guardrails.sh
	@bash ./tests/runtime/test_stress_run_execute.sh

binance-historical-sync-sample:
	@python3 -c "from pathlib import Path; import zipfile; repo_root = Path.cwd(); tmp_root = repo_root / '.tmp-binance-public'; base = tmp_root / 'data' / 'futures' / 'um' / 'daily' / 'aggTrades'; \
for symbol in ('BTCUSDT', 'ETHUSDT'): \
    (base / symbol).mkdir(parents=True, exist_ok=True); \
    csv_path = repo_root / 'fixtures' / 'binance-historical-adapter' / f'{symbol}-aggTrades-2026-03-10.csv'; \
    archive = zipfile.ZipFile(base / symbol / f'{symbol}-aggTrades-2026-03-10.zip', 'w', compression=zipfile.ZIP_DEFLATED); \
    archive.writestr(csv_path.name, csv_path.read_text(encoding='utf-8')); \
    archive.close()"
	@./services/binance-historical-adapter/run.sh sync BTCUSDT 2026-03-10 2026-03-10 --repo-root . --base-url "file://$(PWD)/.tmp-binance-public/data/futures/um/daily/aggTrades" --replace

backtest-run:
	@./services/backtest-runner/run.sh run ./fixtures/backtest-runner/sample-backtest/manifest.json --repo-root . --replace

live-capture-fixture:
	@./services/binance-live-capture/run.sh capture-fixture ./fixtures/binance-live-capture/sample-stream.json --capture-id sample-capture --repo-root . --replace

local-paper-simulate:
	@./services/local-paper-engine/run.sh simulate ./fixtures/local-paper-engine/strategies/sample-paper.json ./services/binance-live-capture/captures/sample-capture --session-id sample-paper-session --repo-root . --replace

phase3-vm-verify:
	@bash ./scripts/check-docs.sh
	@bash ./scripts/check-contracts.sh
	@./services/contract-validation/run.sh check
	@bash ./tests/runtime/test_replay_runner_execute.sh
	@bash ./tests/guardrails/test_replay_runner_guardrails.sh
	@bash ./tests/runtime/test_risk_policy_evaluator.sh
	@bash ./tests/guardrails/test_risk_policy_evaluator_guardrails.sh
	@bash ./tests/runtime/test_execution_simulator.sh
	@bash ./tests/guardrails/test_execution_simulator_guardrails.sh
	@bash ./tests/runtime/test_stress_run_execute.sh
	@bash ./tests/runtime/test_binance_historical_adapter.sh
	@bash ./tests/guardrails/test_binance_historical_adapter_guardrails.sh
	@bash ./tests/runtime/test_backtest_runner.sh
	@bash ./tests/guardrails/test_backtest_runner_guardrails.sh
	@bash ./tests/runtime/test_binance_live_capture.sh
	@bash ./tests/guardrails/test_binance_live_capture_guardrails.sh
	@bash ./tests/runtime/test_binance_live_recorder.sh
	@bash ./tests/guardrails/test_binance_live_recorder_guardrails.sh
	@bash ./tests/runtime/test_local_paper_engine.sh
	@bash ./tests/guardrails/test_local_paper_engine_guardrails.sh

test-replay-runtime:
	@bash ./tests/runtime/test_replay_runner_execute.sh

test-replay-guardrails:
	@bash ./tests/guardrails/test_replay_runner_guardrails.sh

test-risk-runtime:
	@bash ./tests/runtime/test_risk_policy_evaluator.sh

test-risk-guardrails:
	@bash ./tests/guardrails/test_risk_policy_evaluator_guardrails.sh

test-execution-runtime:
	@bash ./tests/runtime/test_execution_simulator.sh

test-execution-guardrails:
	@bash ./tests/guardrails/test_execution_simulator_guardrails.sh

test-stress-runtime:
	@bash ./tests/runtime/test_stress_run_execute.sh

test-historical-runtime:
	@bash ./tests/runtime/test_binance_historical_adapter.sh

test-historical-guardrails:
	@bash ./tests/guardrails/test_binance_historical_adapter_guardrails.sh

test-backtest-runtime:
	@bash ./tests/runtime/test_backtest_runner.sh

test-backtest-guardrails:
	@bash ./tests/guardrails/test_backtest_runner_guardrails.sh

test-live-capture-runtime:
	@bash ./tests/runtime/test_binance_live_capture.sh

test-live-capture-guardrails:
	@bash ./tests/guardrails/test_binance_live_capture_guardrails.sh

test-live-recorder-runtime:
	@bash ./tests/runtime/test_binance_live_recorder.sh

test-live-recorder-guardrails:
	@bash ./tests/guardrails/test_binance_live_recorder_guardrails.sh

test-paper-runtime:
	@bash ./tests/runtime/test_local_paper_engine.sh

test-paper-guardrails:
	@bash ./tests/guardrails/test_local_paper_engine_guardrails.sh
