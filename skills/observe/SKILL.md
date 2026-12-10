---
name: observe
description: >
  This skill should be used when the user runs /estack:observe, or says "show me the
  metrics", "is anything slow", "what's the error rate", "how fast is X", or "open Grafana".
  Opens the live metrics view and gives a short snapshot. Read-only.
metadata:
  version: "1.0.0"
---

# eStack observe

Open the live metrics and summarize what they show. Read-only. Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/observability.md`.

1. If the observability container isn't running, offer `/estack:start`. For local-only apps, read the local span store instead (and use the container too if it's up).
2. Open the live view: the matching Grafana dashboard, or Explore with the query in the URL (`http://localhost:3000`). Use the browser tool if one is available, otherwise `open <url>`.
3. Snapshot, for the last 15 minutes unless the user gives a window:
   - Per service or step: request rate, error rate, p50/p95/p99 latency.
   - For local-only apps: p50/p95 per step and the user-felt total.
   - The worst routes or steps by p95 and by error rate.
   - Anything far from its recent normal.
4. Answer the user's question if they asked one ("why is X slow?": find slow traces for X, show the span breakdown, name the slowest span).

Offer, don't do: record a real problem in `bugs.json` (`found_by: observe`) with the evidence, or `/estack:log` for the related logs.
