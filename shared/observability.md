# Observability

Used by greenfield and brownfield (to set up), harden and grind (trace check), and observe and right-size (to read).

**When this applies.** Apps with a server: always. Local-only apps: only if the user asked for telemetry (see "Platform rules" in `shared/conventions.md`). A repo has telemetry on exactly when `scripts/check-trace` exists; where it doesn't, nothing in this file applies and no skill or agent adds spans, a span store or a trace check.

## The observability container

One container, separate from the app's containers, in `compose.observability.yaml`:

- `grafana/otel-lgtm` (pinned version, never `latest`): an OpenTelemetry Collector receiving OTLP on 4317 (gRPC) and 4318 (HTTP), plus Grafana (UI on 3000), Tempo (traces), Loki (logs) and Prometheus (metrics). Check the image's current docs for components and ports.
- Data in a named volume so restarts keep history.

It's fine for it to receive nothing at first. Every part sends OTLP to the Collector's address from configuration (`OTEL_EXPORTER_OTLP_ENDPOINT`), never a hard-coded URL, and sets `service.name` (its part id), `service.version` (git commit), and `deployment.environment` (`dev`, `ci`, `prod`).

Dashboards are files under `ops/grafana/`, never clicked together by hand. Start with one per service: request rate, error rate, p50/p95/p99 latency.

## Trace check (`scripts/check-trace`)

1. Run the smoke action with a unique marker (a span attribute `smoke.run_id`).
2. Poll for up to about 15 seconds.
3. Query Tempo's search API for that marker, filtered by `service.name`.
4. Pass only if the trace exists and, when the action crosses parts, has spans from each.

CI and agents run the same script.

## Reading telemetry (observe, right-size)

Read ports and paths from `compose.observability.yaml`, not defaults.
- Metrics: Prometheus HTTP API (`/api/v1/query`, `/api/v1/query_range`) with PromQL.
- Traces: Tempo search and trace-by-id APIs, TraceQL where supported.
- Logs: Loki `query_range` with LogQL; filter by `trace_id` to follow one request.
- In the browser: Grafana Explore at `http://localhost:3000/explore`, with the data source and query in the URL.
- Container CPU and memory: `docker stats --no-stream --format json`, sampled over time. If container metrics are being collected into Prometheus (cAdvisor or the Collector's `docker_stats` receiver), query those instead for longer windows.

## Local-only apps

For apps with no server part the user runs (see Platform rules in `shared/conventions.md`), when the user has turned telemetry on.

**Recording.** OpenTelemetry SDK in the process that does the work (the Electron main process, the Mac app). Sandboxed windows send events over IPC; they don't create spans. One root span per user-felt action (a voice turn, an export), one child span per step (model call, transcription, speech, database write), with attributes for size and cost (input size, audio seconds, tokens, model id).

**Where spans go**, chosen by configuration:
1. **Local span store.** A `spans` table in the app's SQLite file, or a JSONL file in its data folder, with a rolling window (e.g. 7 days). The trace check, observe and log read this, so they work without Docker and in CI.
2. **OTLP to `localhost:4318`, development only, optional.** To the observability container or a small native viewer. Export failures are silent and never slow the app.

Shipped builds keep only the local store. Never send telemetry off the machine by default; remote reporting is an opt-in decision the user makes. Never record prompts, transcripts, audio or replies in spans, only sizes, durations and ids.

**Trace check.** `scripts/check-trace` runs the smoke action with a `smoke.run_id`, then queries the local store (SQL or `jq`) for that root span and its expected child spans.

**Reading.** p50/p95/p99 per span name from the store. The headline number is the user-felt total (the root span's duration). Use the observability container too when it's running. right-size doesn't apply.
