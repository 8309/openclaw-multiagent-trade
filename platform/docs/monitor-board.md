# Monitor Board

The `platform/monitor-board/` directory contains the static frontend for a host-side operations board.

The paired backend reference scripts live in:

- `platform/scripts/codex_monitor_board.py`
- `platform/scripts/audit_live_capture_history.py`

## Intended Responsibilities

- summarize recorder health
- show latest observed price, bid, ask, and mark values
- display short-horizon price change in permille
- show incidents, discontinuities, and quality classifications
- provide explicit operator controls for start, stop, restart, and acknowledgment

## Publication Boundary

This public repository includes:

- the board frontend
- the backend reference logic
- a template watchlist configuration

It does not include:

- a private deployment
- live local audit outputs
- personal runtime state snapshots

Generated audit files should stay untracked.
