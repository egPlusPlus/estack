---
name: start
description: >
  This skill should be used when the user runs /estack:start, optionally with --restart
  [service] or --all, or says "start the app", "run it", "bring it up", "spin it up",
  "restart the app", "restart the api", or "bounce it". Runs scripts/start or
  scripts/restart, waits until the app is healthy, and reports the URLs.
metadata:
  version: "2.1.0"
---

# eStack start

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory.

1. Pick the script: `scripts/restart [service]` with `--restart` (or when the user asked to restart or bounce something), otherwise `scripts/start`.
2. If the script doesn't exist, find how the project starts (README, package scripts, compose files), propose it from the template in `shared/templates.md`, and write it after the user agrees. Starting the app is code, not instructions.
3. Run it. Long-running dev servers run in the background. A restart leaves the observability container running, so telemetry history stays, unless the user asks to restart everything (`--all`).
4. Confirm it's healthy: the health check or smoke action responds, and `docker compose ps` shows no unhealthy containers if there are any.
5. If it fails, show the failing step and the last lines of its logs, and point to the likely cause. Don't change code; suggest `/estack:observe logs` or a fix.

Report: what started or restarted, the app URL, and, where telemetry is on, the Grafana URL (or where the local span store is).
