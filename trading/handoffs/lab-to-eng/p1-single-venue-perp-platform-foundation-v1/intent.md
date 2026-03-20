# Intent

Work ID: p1-single-venue-perp-platform-foundation-v1
Title: Phase 1 Single-Venue Perp Platform Foundation

## Objective

Create the first engineering package for the Phase 1 crypto strategy program. The package should turn the lab's single-venue perpetual futures research direction into a concrete platform foundation with explicit component boundaries, module specs, acceptance rules, and scaffold targets. The goal is to make future research, backtesting, and deterministic execution design buildable without stepping into paper trading or live trading.

## Requested Outputs

- solution outline covering the first platform slice
- module specs for the foundational services and contracts
- measurable acceptance criteria for the first engineering slice
- scaffold notes for repo, data, and deterministic service structure

## Success Criteria

- engineering can name the initial component map and sequencing
- the first module boundaries are explicit enough for `spec-planner`
- acceptance criteria are concrete enough for builders to work against
- scaffolding can start without reopening strategy-level ambiguity
- all outputs stay inside Phase 1 research-lab boundaries

## Non Goals

- no live trading
- no exchange credentials
- no production deployment
- no venue adapter implementation
- no exchange connectivity
- no paper trading control plane
