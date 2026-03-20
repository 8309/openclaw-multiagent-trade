# Platform Architecture

The platform layer wraps the trading runtime with a small host-side control plane.

## Core Split

- Host
  - orchestration, browser, editor, wrapper commands, and oversight surfaces
- Development environment
  - OpenClaw runtime and workflow orchestration
- Trade runtime environment
  - replay, backtesting, live capture, local paper trading, and verification

## Design Goals

- keep risky runtime behavior away from the main host workflow
- keep runtime artifacts local unless they are intentionally promoted
- make recorder health visible without requiring direct shell access first
- keep architecture docs publishable without exposing private machine state

## Public-safe Release Strategy

In this repository, the platform layer is presented as a blueprint:

- architecture stays
- workflow stays
- example code stays
- personal operations history stays out

That lets the repository explain how the system is organized without leaking workstation-specific details.
