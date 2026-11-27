# eStack

Plan, build and run software projects with Claude, one verified step at a time.

eStack turns an idea into an agreed plan and an open-source architecture. It then sets up a repo with Docker, OpenTelemetry and Grafana from the first commit, and builds each feature test-first in its own reviewed pull request. It tracks progress, bugs, performance and live behavior as you go.

## Commands

### Plan and set up

| Command | What it does |
|---|---|
| `/estack:plan` | Sharpens the idea (problem first), lists features, and designs the architecture: front end, backend, and how they connect. Three stages, each approved by you. Writes docs only. |
| `/estack:start` | Creates a private GitHub repo and sets up exactly what the plan says: skeleton, Docker Compose, telemetry, tests, CI, `init.sh`, rules, permissions. Ends with the walking-skeleton PR. |
| `/estack:catch-up` | Catches up from an existing repo, the current chat, saved session summaries, or a mix. Reconstructs the plan, architecture, decisions, features, bugs and progress. You confirm it, and it lists gaps as features to build. |
| `/estack:summarize` | Reads the current chat and writes up key takeaways, decisions with reasons, rejected options, open questions and next steps. Saves to `docs/sessions/` in a repo. |
| `/estack:frontend-design` | Creates, updates or shows the design library. Builds several style prototypes in parallel, and needs your sign-off before any UI is built. |

### Build

| Command | What it does |
|---|---|
| `/estack:build-feature [id] [--parallel N]` | Builds one feature per branch and PR, tests first. Splits features that are too big (with your OK), gets an independent review, and merges when CI passes. Risky PRs wait for you. |
| `/estack:fix [bug-id]` | Records a bug, reproduces it with a failing test, fixes the root cause in its own PR, and keeps the test as a regression guard. |
| `/estack:test` | Audits the test suite: flaky, slow, missing and ineffective tests (mutation testing). Fixes go through PRs. |

### See

| Command | What it does |
|---|---|
| `/estack:progress` | Shows the architecture diagram colored by status, plus the ordered queue, bugs, running work, and what's waiting on you. Checked against GitHub. |
| `/estack:architecture` | Shows the system at any zoom level (context, containers, inside a part, one flow), with the decision behind each part. |
| `/estack:observe` | A snapshot of metrics, traces and logs from Grafana, and answers to "is anything failing?" or "why is X slow?" |
| `/estack:benchmark` | Sets a performance baseline and checks for regressions, using repeated runs and thresholds. |
| `/estack:profile` | Finds the slowest functions and heaviest allocations, and ties them to traces. |

## Subagents

- **feature-builder** builds one feature in its own git worktree. Used for parallel builds.
- **reviewer** checks a PR it didn't write, and reports only problems it proved by running something.
- **prototyper** builds one throwaway experiment or style direction. Several run in parallel.

## What it creates in your repo

| File | Purpose |
|---|---|
| `docs/PLAN.md` | Problem, users, success criteria, non-goals, riskiest assumption |
| `docs/ARCHITECTURE.md` | Mermaid diagrams and the parts table |
| `docs/decisions/` | One record per decision, with your reasons |
| `docs/diagrams/` | Diagrams drawn with diagram-design |
| `docs/design/` | The approved style and screenshots |
| `features.json` | Planned work: behavior, parts, test, status, PR |
| `bugs.json` | Broken work: expected vs saw, severity, regression test |
| `docs/sessions/` | Chat summaries from `/estack:summarize` |
| `bench/baseline.json` | Performance baselines |
| `PROGRESS.md` | Handoff note for the next session |
| `CLAUDE.md` | Working rules |

## Defaults

- Servers and dev infrastructure run in Docker. Web front ends run in Docker; Mac apps run natively from Xcode.
- OpenTelemetry from the first commit, sent to a local Grafana stack (Tempo, Loki, Prometheus/Mimir, Pyroscope).
- Open-source, self-hostable tools are preferred over vendor services. Platform frameworks such as SwiftData are allowed when you choose them knowingly.
- Claude merges PRs once CI and review pass. PRs touching auth, payments, migrations or data deletion wait for you.
- One feature at a time unless you pass `--parallel N` or set `max parallel features` in CLAUDE.md.

## Requirements

The [diagram-design](https://github.com/cathrynlavery/diagram-design) plugin, for every diagram eStack draws (it falls back to Mermaid without it). Also `git`, Docker (Docker Desktop, Colima or OrbStack), the GitHub CLI (`gh`) logged in, the chosen language toolchains, and Xcode for Mac apps. `/estack:start` checks these and tells you what's missing.

## Typical flow

New project:

1. `/estack:plan` → `/estack:start` → `/estack:frontend-design` (if there's a UI)
2. `/estack:build-feature`, repeated; `/estack:fix` when something breaks
3. `/estack:progress` anytime

Existing repo:

1. `/estack:catch-up` → `/estack:progress`
2. `/estack:build-feature`

Planned in a chat:

1. `/estack:summarize` to save the decisions
2. `/estack:catch-up` from this chat (or the summary) → `/estack:start`
