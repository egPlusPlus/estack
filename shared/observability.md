# Observability setup

Used by start (to set up), build-feature (to verify traces), benchmark, profile, and observe.

## Local stack (development)

Run in Docker Compose under a `observability` profile or always-on service set:

- **OpenTelemetry Collector** receiving OTLP on 4317 (gRPC) and 4318 (HTTP), exporting to the backends below.
- **Grafana stack**: Grafana (UI), Tempo (traces), Loki (logs), Prometheus or Mimir (metrics), Pyroscope (continuous profiling).

The quickest dev setup is Grafana's all-in-one `grafana/otel-lgtm` image (Collector + Grafana + Tempo + Loki + Prometheus/Mimir in one container; check its current docs for which components and ports it includes). Use separate containers instead if the user wants to mirror production or needs Pyroscope and the image doesn't include it.

Pin image versions. Never use `latest` in committed Compose files.

## Dashboards as code

Commit Grafana provisioning under `ops/grafana/`:
- `datasources/` pointing at Tempo, Loki, Prometheus/Mimir, Pyroscope.
- `dashboards/` JSON with at least one dashboard per service showing request rate, error rate, and latency percentiles (p50/p95/p99) per route, plus database query latency.

Dashboards are created as files from the first commit, never clicked together by hand.

## Service naming

Every component sets `service.name` (e.g. `api`, `web`, `mac-app`, `worker`) and `service.version` (git commit or app version), and `deployment.environment` (`dev`, `ci`, `prod`).

## Checking a trace arrived (smoke test and build-feature)

1. Trigger the action and record a unique marker (e.g. a request ID, or a span attribute `smoke.run_id`).
2. Wait briefly for export (poll for up to ~15 seconds).
3. Query Tempo's search API for traces with that marker, filtered by `service.name`.
4. Pass only if a trace exists and, when there's a front end and backend, it contains spans from both.

Write this as a small script in the repo (`scripts/check-trace.sh` or equivalent) so CI and Claude use the same check.

## Querying for observe, benchmark and profile

- Metrics: Prometheus HTTP API (`/api/v1/query`) with PromQL.
- Traces: Tempo search and trace-by-ID APIs; TraceQL where supported.
- Logs: Loki `query_range` API with LogQL, filtered by trace ID when following one request.
- Profiles: Pyroscope query API or its Grafana panel.

Read API ports and paths from the repo's Compose file rather than assuming defaults.

## Production (later)

The same Collector config pattern points at wherever production telemetry lives. Record this as an open decision until there's a deployment.
