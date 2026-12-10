---
name: log
description: >
  This skill should be used when the user runs /estack:log, optionally with a service,
  trace id or search text, or says "show me the logs", "what errors are there", "why did
  that fail", or "logs for that request". Opens the logs view and summarizes recent errors.
  Read-only.
metadata:
  version: "1.0.0"
---

# eStack log

Open the logs and summarize what matters. Read-only. Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/observability.md`.

1. If the observability container isn't running, offer `/estack:start`. If logs aren't reaching Loki yet, fall back to `docker compose logs --tail 200 <service>` (or the app's own log output) and say so.
2. Open Grafana Explore on Loki with the query in the URL, filtered by the service, trace id or text given. Use the browser tool if one is available, otherwise `open <url>`.
3. Summarize, for the last 15 minutes unless the user gives a window:
   - Errors and warnings grouped by message, with counts, first and last seen, and one example trace id each.
   - For a trace id: every log line for it in order, with the matching spans from Tempo.
4. Point to the most likely cause of the top error, with the log lines that show it.

Offer, don't do: record a real problem in `bugs.json` (`found_by: log`) with the evidence.
