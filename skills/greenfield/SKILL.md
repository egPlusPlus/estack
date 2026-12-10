---
name: greenfield
description: >
  This skill should be used when the user runs /estack:greenfield, or says "start a new
  project", "set up a new repo with estack", or "new app from scratch". Sets up a new project
  with the bare necessities eStack needs: features.json, bugs.json, AGENTS.md, the
  observability container, start/restart/check scripts, strict types, lint and CI.
metadata:
  version: "1.0.0"
---

# eStack greenfield

Set up a new project with only what eStack needs to work. No planning documents, no app features: those come from `/estack:refine` and `/estack:prototype`.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`, `shared/templates.md` and `shared/observability.md`.

## 0. Check

If the current folder already has code, stop and suggest `/estack:brownfield`. Check that `git` and `gh` are installed, and `docker` unless the app is local-only.

## 1. Ask, in one round

- The project name and one line on what it is.
- The stack, if known (language, framework, where it runs). "Decide later" is fine.
- Does anything run on a server you'll host, or is it local-only? (Outside APIs don't count.)
- What's risky in this project (auth, payments, user data, money, secrets)?
- Should a private GitHub repo be created now? (Needs an explicit yes.)

## 2. Create

1. `git init -b main`, `.gitignore`, `.env.example`.
2. `features.json` (`[]`), `bugs.json` (`[]`), `PROGRESS.md`, `AGENTS.md` and `CLAUDE.md` from the templates. Put the risky areas in `AGENTS.md`.
3. `compose.observability.yaml` and `ops/grafana/dashboards/`. For local-only apps, ask whether they want it as an optional viewer.
4. `scripts/start`, `scripts/restart`, `scripts/check`, `scripts/check-trace`.
5. If the stack is known: the smallest runnable app with one health or smoke action, the OpenTelemetry SDK sending to the Collector (or the local span store for local-only apps), and the strict defaults from `shared/templates.md` (types, lint, boundary validation, one passing test). If the stack isn't decided, `scripts/check` prints "no stack yet" and exits 0, and note the gap in `PROGRESS.md`.
6. `.github/workflows/ci.yml` running `scripts/check` (and the smoke test and trace check once there's an app), plus a secret scan, and `.github/pull_request_template.md`.
7. Propose `.claude/settings.json` from the template; write it only after approval.

## 3. Prove it

Run `scripts/start`, then `scripts/check`, then `scripts/check-trace` if there's an app. Fix anything that fails before finishing. Open Grafana once to confirm it's up.

## 4. Land

Commit `chore: estack setup`. If the user said yes to a repo: `gh repo create <name> --private --source . --remote origin --push`, then offer to turn on branch protection on `main` requiring PRs and CI, with `enforce_admins: false` so status commits can be pushed directly (ask first; it changes repo settings).

## Finish

Tell the user in a few lines: what was created, the start and check commands, the Grafana URL, and next steps: `/estack:refine` to shape the first feature, then `/estack:prototype`.
