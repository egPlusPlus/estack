---
name: observe
description: >
  This skill should be used when the user runs /estack:observe, or asks "show me the
  metrics", "is anything failing", "what's the error rate", "why is X slow right now",
  "show me the logs for that request", or "what's happening in the app". Takes a snapshot of
  metrics, traces and logs from the Grafana stack and answers questions about live behavior.
  Read-only.
metadata:
  version: "0.4.0"
---

# eStack observe

Report what the running system is doing, from its telemetry. Claude can't stream a live view into chat; give a current snapshot and link the matching Grafana dashboards for the live view.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` and `shared/observability.md`.

## Preconditions

Check the stack is running (`docker compose ps`). If not, offer to run `./init.sh`. Environment defaults to local dev; use another only if the repo documents how to reach it and the user asks.

## Default snapshot (no specific question)

For the last 15 minutes unless the user gives a window:
1. **Per service**: request rate, error rate, p50/p95/p99 latency (the RED metrics), from Prometheus/Mimir.
2. **Worst endpoints**: top routes by error rate and by p95 latency.
3. **Recent errors**: the most frequent error log messages from Loki, each with an example trace ID.
4. **Resources**: container CPU and memory if collected; database connection usage and slow queries if available.
5. **Anything abnormal**: values far from their recent baseline.
6. Links to the provisioned Grafana dashboards.

## Questions

Answer by combining signals:
- "Why is X slow?" → find slow traces for X in Tempo, show the span breakdown (which part, which query), pull logs for those trace IDs, and point to the slowest span.
- "Is anything failing?" → error rates and recent error logs, grouped by cause.
- "What happened to request/trace <id>?" → the full trace and its logs, in order.

## Follow-up

Offer, don't do:
- Record a real problem as a bug (`found_by: observe`) with the evidence.
- `/estack:profile` for code-level slowness.
- `/estack:benchmark` to check whether a slowdown is a regression.
