# Platform Layer

This directory is the public-safe platform blueprint for the host/control-plane side of the project.

It is intentionally not a copy of a private workstation state snapshot.

## What Lives Here

- host/control-plane architecture notes
- subsystem intent docs
- monitor-board frontend assets
- reference backend scripts for board status and capture auditing

## What Does Not Live Here

- personal machine paths
- VM IP history
- SSH key paths
- user-level service files tied to one workstation
- current runtime state, capture audits, or deployment history dumps

## Why The Platform Layer Exists

The project is easier to understand when the runtime code and the host/control-plane concerns are separated.

This layer explains:

- why there is a host vs VM split
- how the monitor board fits around recorder oversight
- how research intent, engineering delivery, and runtime execution stay distinct

## Included Reference Surfaces

- `subsystems/`
  - compact role docs for the main platform boundaries
- `monitor-board/`
  - static frontend assets for a host-side oversight board
- `scripts/`
  - example Python backend components for board status and capture auditing
- `docs/`
  - public-safe architecture and workflow notes
