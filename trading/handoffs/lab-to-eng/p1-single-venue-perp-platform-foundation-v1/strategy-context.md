# Strategy Context

## Market Thesis

The broader program is building a disciplined single-venue perpetual futures research lab. The immediate engineering goal is not to optimize alpha; it is to establish a platform foundation that can support future hypothesis testing, reproducible data work, risk reasoning, and deterministic execution design.

## Program Context

- venue scope: one perpetual futures venue only
- phase scope: research and system design only
- human interaction: `lab chief` creates research direction; `eng-chief` converts it into engineering work
- system safety model: LLMs may plan and scaffold, but future order handling must remain deterministic and externally constrained

## Why This Work Item Exists

The lab team now has enough direction to justify the first engineering slice:

- define the initial repo and service boundaries
- define canonical data and replay contracts
- define how research and backtesting components consume those contracts
- define how deterministic execution and risk interfaces should be separated from research logic

## Target Outcome

At the end of this work item, engineering should be able to hand back a clear, reviewable foundation package that later implementation can build on without redesigning the whole system shape.
