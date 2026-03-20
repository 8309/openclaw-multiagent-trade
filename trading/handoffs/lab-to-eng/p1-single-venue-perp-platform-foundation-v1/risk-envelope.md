# Risk Envelope

## Hard Limits

- no live exchange credentials anywhere in this work item
- no direct order placement
- no discretionary LLM-controlled trading loop
- no background service that talks to a real venue
- no deployment to public infrastructure

## Engineering Guardrails

- deterministic execution boundaries must be explicit
- risk policy must be encoded as a separate contract, not buried inside strategy prose
- replayability and auditability take priority over speed
- repo and service structure must support later review by planner and inspector agents

## Failure Conditions To Avoid

- mixing research logic with execution control
- hiding critical decisions inside prompts instead of interface docs
- creating scaffolds that imply live trading capability
- introducing module boundaries that cannot later enforce risk limits cleanly
