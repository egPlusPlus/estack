---
name: greenfield
description: >
  This skill should be used when the user runs /estack:greenfield, or says "start a new
  project", "set up a new repo with estack", or "new app from scratch". Sets up a new project
  with the bare necessities eStack needs: features.json, bugs.json, AGENTS.md, the
  observability container, start/restart/check scripts, strict types, lint and CI. If the
  folder already has an architecture or prototype folder, builds the feature list from them
  and hands off to /estack:grind.
metadata:
  version: "1.1.0"
---

# eStack greenfield

Set up a new project with only what eStack needs to work. Without planning inputs, app features come later from `/estack:refine` and `/estack:prototype`. With them, greenfield builds the feature list and starts `/estack:grind`.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`, `shared/templates.md` and `shared/observability.md`.

## 0. Check

1. Look for planning inputs at the top level and under `docs/`, matching names case-insensitively:
   - **Architecture**: a folder named `architecture` or `arch`, or an `ARCHITECTURE.md` file.
   - **Prototype**: a folder named `prototype`, `prototypes` or `proto`.
2. If the folder has code other than these, stop and suggest `/estack:brownfield`. Planning inputs on their own don't count as an existing project.
3. Check that `git` and `gh` are installed, and `docker` unless the app is local-only.

If there are planning inputs, read all of them before asking anything:
- From the architecture: the parts, the stack, what runs on a server versus locally, data stores, outside services, and anything marked risky.
- From the prototype: what it actually does (run it if its README or package scripts say how), which behaviors it demonstrates, and its shortcuts (hard-coded values, missing error handling, no validation, no tests).
- Where they disagree, the architecture says what to build and the prototype shows what was tried. List the disagreements for the user instead of picking one silently.

## 1. Ask, in one round

Skip any question the planning inputs already answer, and show what you took from them so the user can correct it.

- The project name and one line on what it is.
- The stack, if known (language, framework, where it runs). "Decide later" is fine.
- Does anything run on a server you'll host, or is it local-only? (Outside APIs don't count.)
- What's risky in this project (auth, payments, user data, money, secrets)?
- Should a private GitHub repo be created now? (Needs an explicit yes. With planning inputs, say that `/estack:grind` needs the repo to open pull requests.)

## 2. Create

1. `git init -b main`, `.gitignore`, `.env.example`.
2. `features.json` (`[]`), `bugs.json` (`[]`), `PROGRESS.md`, `AGENTS.md` and `CLAUDE.md` from the templates. Put the risky areas in `AGENTS.md`.
3. `compose.observability.yaml` and `ops/grafana/dashboards/`. For local-only apps, ask whether they want it as an optional viewer.
4. `scripts/start`, `scripts/restart`, `scripts/check` (with `--changed`), `scripts/check-trace`, `scripts/setup-worktree`.
5. If the stack is known: the smallest runnable app with one health or smoke action, the OpenTelemetry SDK sending to the Collector (or the local span store for local-only apps), and the strict defaults from `shared/templates.md` (types, lint, boundary validation, one passing test). If the stack isn't decided, `scripts/check` prints "no stack yet" and exits 0, and note the gap in `PROGRESS.md`.
6. `.github/workflows/ci.yml` running `scripts/check` (and the smoke test and trace check once there's an app), plus a secret scan, and `.github/pull_request_template.md`.
7. Propose `.claude/settings.json` from the template; write it only after approval.

## 3. Prove it

Run `scripts/start`, then `scripts/check`, then `scripts/check-trace` if there's an app. Fix anything that fails before finishing. Open Grafana once to confirm it's up.

## 4. Land

Leave the architecture and prototype folders where they are and commit them with the setup. Add a line to `AGENTS.md`: the prototype is reference only; port its behavior with the project's types and tests, never copy its shortcuts.

Commit `chore: estack setup`. If the user said yes to a repo: `gh repo create <name> --private --source . --remote origin --push`, then offer to turn on branch protection on `main` requiring PRs and CI, with `enforce_admins: false` so status commits can be pushed directly (ask first; it changes repo settings).

## 5. Feature list (only with planning inputs)

1. Write `features.json` from the planning inputs, following the schema in `shared/conventions.md`:
   - One entry per observable behavior, each provable by one verify command. Split anything that needs two. Don't split for size.
   - Order so each part is reachable early: the thinnest path through every part first, then features in the order the architecture depends on them, with `depends_on` set.
   - Behaviors the prototype already demonstrates get a `reference` field with the prototype path that shows them. They're still `not_started`: the prototype is reference code, not merged work.
   - Mark `risky` from the architecture and the user's answers.
   - Anything the architecture plans but leaves undecided becomes a `blocked` entry with the open question as `blocked_reason`.
2. Show the list as a short table (id, behavior, depends on, risky, reference) and the disagreements found in step 0. Revise until the user approves it. This is the one stop before agents start building.
3. Commit and push `chore: status <ids>` on `main`.

## 6. Hand off to grind (only with planning inputs)

If there's a GitHub repo and `scripts/check` passes, invoke `/estack:grind` with no arguments, so it works through the approved list in order. If there's no repo, stop and say that `/estack:grind` needs one; offer to create it.

## Finish

Without planning inputs, tell the user in a few lines: what was created, the start and check commands, the Grafana URL, and next steps: `/estack:refine` to shape the first feature, then `/estack:prototype`.

With planning inputs, grind reports at the end of its run. Before it starts, say in one line how many features were created and that grind is starting.
