# Security Policy

## Scope

This repository is published as a public, keyless-first research sandbox.

Please report:

- credential leakage
- secret material accidentally committed to the repository
- unsafe defaults that could enable real-money trading
- monitor-board or control-plane issues that would expose private host data

Please do not report:

- missing live-trading features
- absence of keyed exchange workflows in the public default path

## Reporting

Open a private GitHub security advisory or contact the maintainer privately before publishing details if the issue involves:

- secrets
- private infrastructure exposure
- path or token leakage
- unintended venue-side execution capability

## Expected Security Boundaries

- No live exchange credentials in repository defaults
- No live-money execution path in the public release
- No personal host state or VM baselines in source control
- No hidden runtime data bundled into tracked files
