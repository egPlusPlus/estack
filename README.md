# eStack

Prototype fast, harden properly, and let agents grind through the rest, with every change checked by something other than the agent that made it.

## How it works

1. **Set up**: `/estack:greenfield` for a new project, `/estack:brownfield` for an existing one, then `/estack:doctor` to confirm it's ready.
2. **Shape the work**: `/estack:refine` turns one task into a deeper one, and `/estack:plan` turns an architecture doc or prototype into an ordered list. Both add to `features.json`. A refactor ("remove every `any` from src/") becomes `"kind": "refactor"` entries with a measured finish line, and grind builds them like any other entry.
3. **See it work**: `/estack:prototype` builds it fast on a `proto/<id>` branch, with no tests.
4. **Make it solid**: `/estack:harden` adds types, invariants, tests and checks, and opens a reviewed PR.
5. **Scale out**: `/estack:grind` starts a builder session per item (subagents in the terminal), with a separate reviewer agent for each PR.
6. **Run and watch**: `/estack:start` (and `--restart`), `/estack:observe` (metrics or logs), `/estack:right-size`.

## Commands

| Command | What it does |
|---|---|
| `/estack:greenfield` | Sets up a new project with the bare necessities: `features.json`, `bugs.json`, `AGENTS.md`, the observability container, start, restart and check scripts, strict types, lint and CI. With an architecture or prototype folder present, hands off to `/estack:plan`. |
| `/estack:brownfield` | Adopts an existing project: records its features and bugs, adds what eStack needs without disturbing how it runs, and lists gaps as features. |
| `/estack:doctor` | Checks that the repo is ready for grind: tools, files, scripts, a green `main`, branch protection, permissions, Docker resources and builder skills. Read-only unless you approve a fix. |
| `/estack:refine` | Makes a task deeper, not bigger: what a top professional would add, the rawest sources, the tools, and checks with pass bars. Adds the result to `features.json` after you approve. Runs only when you type it. |
| `/estack:plan [path]` | Turns architecture and prototype material into an ordered, dependency-linked `features.json` for your approval, then offers `/estack:grind`. Adds to an existing list without renumbering it. |
| `/estack:prototype [id or description]` | Makes a feature work as fast as possible on `proto/<id>`. No tests. Shortcuts are marked `PROTO:` for harden to remove. |
| `/estack:harden [branch, feature id or bug id]` | Finds which tests exist, then strengthens the change in order: code, then static checks, then minimal prose. Ends with a PR reviewed by a different agent. |
| `/estack:grind [ids] [--parallel N] [--figure-it-out]` | Builder sessions (subagents in the terminal) work through features and bugs in order, each in its own worktree, so you can open and steer any of them. A separate reviewer agent checks each PR, CI decides, and only the main session merges. Each turn it starts from GitHub's state (any PR without a review gets one), logs a timeline of every stage, and keeps items that share a conflict-prone file apart. `--figure-it-out` lets agents settle decisions a quick throwaway prototype can answer, so a run keeps going while you're away; every call is recorded in its PR and `PROGRESS.md`. |
| `/estack:start [--restart [service] \| --all]` | Runs `scripts/start`, or `scripts/restart` with `--restart`, and confirms the app is healthy. A restart leaves the observability container running unless `--all`. |
| `/estack:observe [logs] [service, trace id or text]` | Opens the live metrics in Grafana and summarizes rates, errors and latency; with `logs`, groups recent errors with their traces. |
| `estack:refactoring` | The rules builders follow for `"kind": "refactor"` entries: a finish line a command can measure, behavior pinned first, a codemod instead of hand edits, callers moved then the old code deleted, splitting by responsibility rather than size, per-feature modules instead of shared lists that cause merge conflicts, and a lint rule so the old shape can't return. Builders get it automatically; type `/estack:refactoring` to load it yourself. |
| `estack:typescript` | Not a command. The TypeScript rules builders follow for every `.ts` and `.tsx` file, with an example per rule. Listed under "Builder skills" in `AGENTS.md`. |
| `/estack:right-size` | Measures each container's CPU and memory under load and sets limits in the compose files. |

## Where a fix goes

Every problem is fixed at the highest layer that can hold it:

1. **Code**: better architecture, stronger types and invariants, clear boundaries. Agents copy what exists and take the shortest path, so make the easy thing the right thing, and problems disappear for good.
2. **Static checks**: lint rules, tests, CI, and formal verification where it pays off. Cheap and token-efficient ways to catch problems early.
3. **Prose**: comments, `AGENTS.md`, rules. Only for what can't be enforced, and kept minimal.

How builders write and test the code within that order (tests that prove behavior, fixing causes rather than symptoms, tools for repeated edits) is in `shared/principles.md`.

## Agents never check their own work

- **builder** builds, hardens or fixes one item in its own worktree and opens a PR. It never merges.
- **reviewer** checks a PR it didn't write and reports only problems it proved by running something.
- CI is required by branch protection, so it holds even if an agent ignores a rule.

## What it creates in your repo

| File | Purpose |
|---|---|
| `features.json` | The work list: behavior, kind (`feature` or `refactor`), status (`not_started` → `prototyped` → `in_review` → `merged`), branch, verify command, PR |
| `bugs.json` | Expected vs saw, severity, regression test |
| `AGENTS.md` | The few rules code can't enforce (`CLAUDE.md` points to it) |
| `PROGRESS.md` | Handoff note for the next session |
| `scripts/start`, `restart`, `check` (full or `--changed`), `check-trace`, `setup-worktree` | Running and checking the app, and readying a worktree from the package cache, as code |
| `compose.observability.yaml` | Grafana, Tempo, Loki, Prometheus and the OpenTelemetry Collector in one container |

## Defaults

- OpenTelemetry from the first commit. Telemetry goes to its own container, separate from the app.
- Servers run in Docker. Local-only apps (no server you run) need no Docker: telemetry goes to a local span store, and Grafana is an optional viewer.
- PRs touching auth, payments, migrations, data deletion or secrets wait for you to merge.

## Requirements

`git`, the GitHub CLI (`gh`) logged in, and Docker (Docker Desktop, Colima or OrbStack) unless the app is local-only.
