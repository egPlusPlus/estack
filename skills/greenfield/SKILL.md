---
name: greenfield
description: >
  This skill should be used when the user runs /estack:greenfield, or says "start a new
  project", "set up a new repo with estack", or "new app from scratch". Sets up a new project
  with the bare necessities eStack needs: features.json, bugs.json, AGENTS.md, the
  observability container, start/restart/check scripts, strict types, lint and CI. If the
  folder already has an architecture or prototype folder, hands off to /estack:plan to build
  the feature list from them.
metadata:
  version: "2.0.0"
---

# eStack greenfield

Set up a new project with only what eStack needs to work. Without planning inputs, app features come later from `/estack:refine` and `/estack:prototype`. With them, greenfield hands off to `/estack:plan`, which builds the feature list and starts `/estack:grind`.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`, `shared/templates.md` and `shared/observability.md`.

## 0. Check

1. Look for planning inputs at the top level and under `docs/`, matching names case-insensitively:
   - **Architecture**: a folder named `architecture` or `arch`, or an `ARCHITECTURE.md` file.
   - **Prototype**: a folder named `prototype`, `prototypes` or `proto`.
2. If the folder has code other than these, stop and suggest `/estack:brownfield`. Planning inputs on their own don't count as an existing project.
3. Check that `git` and `gh` are installed, and `docker` unless the app is local-only.

If there are planning inputs, skim them only enough to answer step 1's questions (the stack, server or local-only, risky areas). `/estack:plan` reads them in full later.

## 1. Ask, in one round

Skip any question the planning inputs already answer, and show what you took from them so the user can correct it.

- The project name and one line on what it is.
- The stack, if known (language, framework, where it runs). "Decide later" is fine.
- Does anything run on a server you'll host, or is it local-only? (Outside APIs don't count.)
- What's risky in this project (auth, payments, user data, money, secrets)?
- Should a private GitHub repo be created now? (Needs an explicit yes. With planning inputs, say that `/estack:grind` needs the repo to open pull requests.)

## 2. Create

1. `git init -b main`, `.gitignore`, `.env.example`.
2. `features.json` (`[]`), `bugs.json` (`[]`), `PROGRESS.md`, `AGENTS.md` and `CLAUDE.md` from the templates. Put the risky areas in `AGENTS.md`, and fill "Builder skills" as `shared/templates.md` describes.
3. `compose.observability.yaml` and `ops/grafana/dashboards/`. For local-only apps, ask whether they want it as an optional viewer.
4. `scripts/start`, `scripts/restart`, `scripts/check` (with `--changed`), `scripts/check-trace`, `scripts/setup-worktree`.
5. If the stack is known: the smallest runnable app with one health or smoke action, the OpenTelemetry SDK sending to the Collector (or the local span store for local-only apps), and the strict defaults from `shared/templates.md` (types, lint, boundary validation, one passing test). If the stack isn't decided, `scripts/check` prints "no stack yet" and exits 0, and note the gap in `PROGRESS.md`.
6. `.github/workflows/ci.yml` running `scripts/check` (and the smoke test and trace check once there's an app), plus a secret scan, and `.github/pull_request_template.md`.
7. Propose `.claude/settings.json` from the template; write it only after approval.

## 3. Prove it

Run `scripts/start`, then `scripts/check`, then `scripts/check-trace` if there's an app. Fix anything that fails before finishing. Open Grafana once to confirm it's up. After landing (step 4), run the `/estack:doctor` checks and fix anything missing.

## 4. Land

Leave the architecture and prototype folders where they are and commit them with the setup.

Commit `chore: estack setup` on branch `chore/estack-setup`, never on `main`. If the user said yes to a repo:
1. `gh repo create <name> --private --add-readme`, so GitHub creates `main` itself and nothing is pushed to it.
2. `git remote add origin <url> && git fetch origin`, then `git rebase origin/main` on `chore/estack-setup` (if both have a README, keep the setup's).
3. Push the branch and open a PR. Merge it once CI passes.
4. Offer to turn on branch protection on `main` requiring PRs and CI, with `enforce_admins: true` (ask first; it changes repo settings).

## 5. Plan (only with planning inputs)

Invoke `/estack:plan`. It writes the feature list, gets the user's approval, and starts `/estack:grind` if there's a repo and `scripts/check` passes.

## Finish

Without planning inputs, tell the user in a few lines: what was created, the start and check commands, the Grafana URL, and next steps: `/estack:refine` to shape the first feature, then `/estack:prototype`.

With planning inputs, plan and then grind report. Before handing off, say in one line what was set up and that `/estack:plan` is next.
