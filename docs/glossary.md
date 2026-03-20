# Glossary

## Contract-first

The repository uses explicit contract files and catalogs to define boundaries between services and artifacts.

## Keyless-first

The default path does not require exchange credentials. Public market data and fixture-driven flows come first.

## Replay runner

The service that validates manifests, prepares offline runs, and coordinates replay execution outputs.

## Local paper trading

Order and position simulation that stays local to the runtime. It does not send orders to an exchange.

## Handoffs

Structured lab-to-engineering and engineering-to-lab artifacts stored under `trading/handoffs/`.

## Platform layer

The host/control-plane blueprint and oversight surfaces that sit around the trading runtime.

## Trading layer

The code that owns contracts, fixtures, services, tests, and paper/runtime behavior.
