---
name: restart
description: >
  This skill should be used when the user runs /estack:restart, optionally with a service
  name, or says "restart the app", "restart the api", or "bounce it". Runs scripts/restart,
  waits until the app is healthy, and reports.
metadata:
  version: "1.0.0"
---

# eStack restart

1. If `scripts/restart` doesn't exist, propose one from the template in `shared/templates.md` (the plugin's `shared/` folder, two levels up from this skill's directory) and write it after the user agrees.
2. Run `scripts/restart [service]`. Leave the observability container running unless the user asks to restart everything (`--all`), so telemetry history stays.
3. Confirm it's healthy the same way `/estack:start` does. If it fails, show the failing step and the last lines of its logs.

Report: what restarted, and that it's healthy (or what failed).
