---
name: observe
description: >
  This skill should be used when the user runs /estack:observe, optionally with "logs", a
  service, a trace id or search text, or says "show me the metrics", "is anything slow",
  "what's the error rate", "how fast is X", "open Grafana", "show me the logs", "what errors
  are there", "why did that request fail", or "logs for that request". Opens the live metrics
  or logs view and gives a short snapshot. Read-only.
metadata:
  version: "2.2.0"
---

# eStack observe

Open the live metrics or logs and summarize what matters. Read-only. Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/observability.md`.

Mode: **logs** if the user passed `logs` or a trace id, or asked about logs, errors or why something failed; otherwise **metrics**.

## 1. Check

If the repo has no telemetry (no `scripts/check-trace`), say so: metrics mode has nothing to read. Fall back to the app's own logs for logs mode, and mention that telemetry is opt-in for local-only apps (see "Platform rules" in `shared/conventions.md`) without setting it up unasked.

If the observability container isn't running, offer `/estack:start`. For local-only apps, read the local span store instead (and use the container too if it's up). In logs mode, if logs aren't reaching Loki yet, fall back to `docker compose logs --tail 200 <service>` (or the app's own log output) and say so.

## 2. Open the live view

Grafana at `http://localhost:3000`: the matching dashboard, or Explore with the data source and query in the URL (Prometheus or Tempo for metrics, Loki for logs, filtered by the service, trace id or text given). Use the browser tool if one is available, otherwise `open <url>`.

## 3. Snapshot

Follow "Explain the number" in `shared/principles.md`: give counts and spread, not just averages, and say what else a number could be measuring before calling something slow or broken.

For the last 15 minutes unless the user gives a window.

**Metrics:**
- Per service or step: request rate, error rate, p50/p95/p99 latency.
- For local-only apps: p50/p95 per step and the user-felt total.
- The worst routes or steps by p95 and by error rate.
- Anything far from its recent normal.
- If the user asked a question ("why is X slow?"): find slow traces for X, show the span breakdown, name the slowest span.

**Logs:**
- Errors and warnings grouped by message, with counts, first and last seen, and one example trace id each.
- For a trace id: every log line for it in order, with the matching spans from Tempo.
- The most likely cause of the top error, with the log lines that show it.

## Offer, don't do

Record a real problem in `bugs.json` (`found_by: observe`, or `log` for one found in logs) with the evidence, once the user agrees. From metrics, offer the logs for the same window; from logs, offer the metrics.
