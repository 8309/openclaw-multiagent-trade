# codex-dev-vm Role

`codex-dev-vm` is the development and OpenClaw runtime VM.

It is for:

- running OpenClaw
- browser/dashboard-driven control of the OpenClaw gateway
- agent workflows and development-side orchestration
- hosting the `ai-dev-server` workspace in an isolated guest

It is not for:

- trading runtime experiments
- exchange/network-risky trading processes
- acting as the host control plane

Operational expectation:

- OpenClaw gateway runs here on a guest-local dashboard endpoint
- the host reaches it through a host-side tunnel or equivalent local bridge
- day-to-day entrypoint from the host is `codex-dev-openclaw`
