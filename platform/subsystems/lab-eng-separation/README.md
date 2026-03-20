# Lab / Engineering Separation

The project intentionally separates research intent from engineering execution.

`lab` is for:

- strategy research
- risk framing
- hypothesis generation
- deciding what should be handed to engineering

`eng` is for:

- system planning
- module specs
- acceptance rules
- builder dispatch and scaffold execution

The boundary is:

- `lab chief` defines and approves the upstream handoff
- `eng-chief` converts that handoff into engineering artifacts
- shared coordination happens through `handoffs/` in the trading repo

This separation exists so that:

- research intent is not overwritten by implementation convenience
- engineering decisions stay reviewable and auditable
- builders do not become the source of truth for strategy direction
