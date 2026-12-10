---
name: start
description: >
  This skill should be used when the user runs /estack:start, or says "start the app", "run
  it", "bring it up", or "spin it up". Runs scripts/start, waits until the app is healthy, and
  reports the URLs.
metadata:
  version: "1.0.0"
---

# eStack start

1. If `scripts/start` doesn't exist, find how the project starts (README, package scripts, compose files), propose a `scripts/start` from the template in `shared/templates.md` (the plugin's `shared/` folder, two levels up from this skill's directory), and write it after the user agrees. Starting the app is code, not instructions.
2. Run `scripts/start`. Long-running dev servers run in the background.
3. Confirm it's healthy: the health check or smoke action responds, and `docker compose ps` shows no unhealthy containers if there are any.
4. If it fails, show the failing step and the last lines of its logs, and point to the likely cause. Don't change code; suggest `/estack:log` or a fix.

Report: what's running, the app URL, and the Grafana URL (or where the local span store is, for local-only apps).
