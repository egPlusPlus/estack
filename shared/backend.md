# Backend walkthrough

Used by plan (to decide) and start (to set up). This walkthrough is the same whatever the front end is.

## First: does the project need a backend you run?

| Option | When | Available for |
|---|---|---|
| None | All data stays on the device | Native front ends only |
| Platform sync (iCloud/CloudKit) | Sync one user's data across their Apple devices, no server to run | Apple front ends only |
| Your own backend | Users share data, accounts, web or Windows versions, server-side processing, secrets that can't ship in an app, or no iCloud dependency | Any front end |

A web front end always needs a backend. If the answer is "your own backend", walk through the rest.

## Decisions to walk through

For each: options, a recommended default with a one-line reason, then ask what the user prefers and why. Prefer open source and self-hostable.

1. **Language and framework**: ask what the user knows and enjoys first.
   - TypeScript: Fastify, Hono, NestJS
   - Python: FastAPI, Django
   - Go: standard library + chi, or Echo
   - Swift (if there's a Swift client and the user wants to share model code): Vapor, Hummingbird
   - Others on request (Rust/Axum, Kotlin/Ktor, Elixir/Phoenix)
2. **API style**: REST with an OpenAPI spec (default), GraphQL, or gRPC. REST + OpenAPI is the easiest to generate clients from and to test.
3. **Database**: Postgres (default) or SQLite for small single-server projects. Migrations tool that fits the framework (e.g. Alembic, Prisma/Drizzle, goose, Fluent).
4. **Extras, only when a feature needs them** (don't add speculatively):
   - Cache: Valkey (open-source Redis fork)
   - Background jobs: a Postgres-backed job queue first; NATS or RabbitMQ when needed
   - Auth: a framework library for simple cases; Keycloak or Authentik for SSO or many clients
   - File storage: local volume in dev, S3-compatible store (MinIO or SeaweedFS) when needed
5. **Reverse proxy**: Caddy (automatic HTTPS, simplest) or Traefik.
6. **Hosting later**: note the options (a VPS with Docker Compose, Kubernetes, a container platform) but don't decide until there's something to deploy. Record as an open decision.

Experiment-settled questions (prototype, don't ask): query performance for the expected data size, whether a library handles a needed case, framework startup time and memory.

## How it runs

- Everything in Docker Compose: backend service(s), database, extras, reverse proxy, plus the observability stack in `observability.md`.
- Configuration through environment variables, with `.env.example` committed and `.env` git-ignored.
- Health endpoint (`/healthz`) used by Compose health checks and the smoke test.

## Tooling start sets up

| Check | Tool (pick per language) |
|---|---|
| Unit | pytest, Vitest, `go test`, Swift Testing |
| Integration | Testcontainers (real Postgres etc. per test run) |
| Contract | Validate responses against the OpenAPI spec (e.g. Schemathesis, or the framework's spec validation) |
| Lint | Ruff, ESLint/Biome, golangci-lint, SwiftLint |
| Types | mypy/Pyright, `tsc`, the compiler |
| Load / benchmark | k6 |

## Telemetry

- The language's OpenTelemetry SDK with auto-instrumentation for the HTTP framework and database driver.
- Export traces, metrics and logs over OTLP to the Collector.
- Use OpenTelemetry semantic conventions for attribute names (`http.route`, `db.system`, and so on).
- Accept incoming W3C `traceparent` headers so front-end actions link to backend spans.
- Structured JSON logs that include trace and span IDs.

## Walking skeleton contribution

One endpoint that writes a row and returns it, with a migration, an integration test against a real database container, and spans for the HTTP request and the database query.
