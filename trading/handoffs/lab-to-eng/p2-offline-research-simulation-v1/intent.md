# Intent

Work ID: p2-offline-research-simulation-v1
Title: Phase 2 Offline Research And Simulation

## Objective

Turn the Phase 1 contract and replay-preparation foundation into a strict, offline-only research execution pipeline that runs inside `codex-trade-vm`. The pipeline must execute manifest-driven replay research, perform fail-closed risk evaluation, perform deterministic execution simulation, and produce reproducible artifacts that can be intentionally promoted back to the host for review.

## Requested Outputs

- solution outline
- module specs
- acceptance criteria
- scaffolding notes
- offline-run execution path
- risk-policy evaluator
- deterministic execution simulator
- host artifact pull-back
- strong negative-path and guardrail tests

## Non Goals

- no live trading
- no exchange credentials
- no production deployment
- no venue adapters
- no paper-trading control plane
- no network clients
