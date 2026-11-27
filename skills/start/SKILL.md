---
name: start
description: >
  This skill should be used when the user runs /estack:start, says "set up the repo",
  "start the project", or "scaffold it" after a plan exists. Creates a private GitHub repo
  and sets up exactly what docs/PLAN.md and docs/ARCHITECTURE.md describe: project skeleton,
  Docker Compose, OpenTelemetry and Grafana, tests, linting, type checks, CI, init.sh,
  CLAUDE.md rules, permissions, and the walking-skeleton PR.
metadata:
  version: "0.4.0"
---

# eStack start

Build what the approved plan says. Make no new architecture decisions. If something the setup needs is undecided, ask, then record it as a decision.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`, `shared/templates.md`, `shared/observability.md`, and the walkthrough file for each part in the plan (`frontend-web.md`, `frontend-mac.md`, `backend.md`, `connecting.md`).

## 0. Preconditions

1. If `docs/PLAN.md`, `docs/ARCHITECTURE.md` or `features.json` is missing, tell the user to run `/estack:plan` first and stop.
2. Check prerequisites and stop with install instructions for anything missing: `git`, `docker` and `docker compose`, `gh` logged in (`gh auth status`), the chosen language toolchains, and `xcodebuild` if there's a Mac app.

## 1. GitHub repo

1. Propose a repo name (from the plan) and confirm it with the user. Creating a repo needs their explicit yes.
2. `git init` if needed, then `gh repo create <name> --private --source . --remote origin`.
3. Push the plan docs as the first commit on `main`.

## 2. Project skeleton

Create a minimal, runnable starting point for each part in the parts table, using the framework's standard project generator where one exists:
- Backend under `services/<part>/` (or `api/` for a single backend) with a `/healthz` endpoint.
- Web front end under `apps/web/`.
- Mac app under `apps/mac/`, with debug/release server URL configuration, the outgoing-network entitlement if sandboxed, and ATS allowing HTTP only for localhost in debug.
- `api/openapi.yaml` if there's an API, with generated clients for each front end.

## 3. Containers and telemetry

1. `compose.yaml` with each server part, the database, extras, the reverse proxy, the OpenTelemetry Collector and the Grafana stack. Pin image versions. Health checks on each service.
2. OpenTelemetry SDK wired into every part, with `service.name` set to its part id.
3. Grafana provisioning and one dashboard per service under `ops/grafana/`.
4. `scripts/check-trace.sh` as described in `shared/observability.md`.

## 4. Checks

1. For each part, set up the test runner, linter, formatter and type checker from its walkthrough file, plus the test levels the plan chose (integration with Testcontainers, contract tests, Playwright or XCUITest).
2. Add one trivial passing test per part and `scripts/smoke.sh`.
3. Run every check locally and record the exact commands.
4. Fill in `verify` and `test_level` for each feature in `features.json`, using the test level that actually proves its behavior (often e2e for user-facing behavior, not unit).

## 5. Repo hygiene

- `.env.example` committed, `.env` git-ignored. No secrets in the repo.
- `.gitignore` for each stack.
- `renovate.json`.
- `.github/workflows/ci.yml` per the outline in templates, including the secret scan.
- `.github/pull_request_template.md`.

## 6. init.sh, PROGRESS.md, CLAUDE.md

1. `init.sh` and `scripts/check-prereqs.sh` from the templates, adapted to the stack. Run `./init.sh` and confirm it passes end to end, including the trace check.
2. `PROGRESS.md` from the template.
3. Append the CLAUDE.md working-rules section with the real commands.

## 7. Permissions

Propose `.claude/settings.json` from the template, adapted to the stack and to the risky actions named in the plan. Show it to the user and write it only after they approve.

## 8. Push and protect

1. Commit the setup on a branch `chore/setup`, push, open a PR, wait for CI to pass, and merge it (setup is not risky). If CI fails, fix and repeat.
2. Turn on branch protection for `main`: require the CI jobs to pass and require PRs. Use `gh api` and confirm with the user before changing repo settings.

## 9. Walking skeleton

Run `/estack:build-feature skeleton-00`. This proves the whole pipeline (every part, the database, CI, and a connected trace in Grafana) before any real feature depends on it.

## Finish

Tell the user briefly:
- the repo URL
- the command for each check, and that `./init.sh` brings everything up
- where Grafana is (local URL)
- whether `skeleton-00` merged
- next: `/estack:frontend-design` if any feature touches the UI, otherwise `/estack:build-feature`
