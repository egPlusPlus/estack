# eStack conventions

Every `/estack:*` command follows these rules. Read this file before acting.

## Files in the user's repo

| File | Written by | Purpose |
|---|---|---|
| `docs/PLAN.md` | plan | Problem, users, success criteria, non-goals, riskiest assumption |
| `docs/ARCHITECTURE.md` | plan | Mermaid diagrams of front ends, backend, data flow, at C4 levels |
| `docs/decisions/NNNN-title.md` | plan, frontend-design, build-feature | One decision record per choice |
| `docs/diagrams/` | plan, architecture, progress, catch-up | Diagrams drawn with diagram-design (HTML/SVG/PNG) |
| `docs/design/` | frontend-design | Design library notes, approved style, prototype screenshots |
| `features.json` | plan (behaviors), start (verify commands), main session (status) | Planned work |
| `bugs.json` | fix, test, benchmark, observe, main session | Broken work |
| `docs/sessions/` | summarize | Chat summaries: takeaways, decisions, open questions, next steps |
| `bench/baseline.json` | benchmark | Performance baselines with the commit they came from |
| `PROGRESS.md` | main session | Short handoff note: state, dead ends, lessons, "never" list |
| `CLAUDE.md` | start | Working rules loaded every session |

`/estack:catch-up` may create any of these when adopting an existing repo or catching up from a chat or session summaries, marking inferred content for the user to confirm.

## features.json

```json
{
  "id": "auth-02",
  "behavior": "An expired session redirects to /login, not /dashboard",
  "parts": ["api", "mac-app"],
  "test_level": "e2e",
  "verify": "pytest tests/e2e/test_auth.py::test_expired_session_redirect",
  "depends_on": ["auth-01"],
  "touches_ui": true,
  "risky": false,
  "status": "not_started",
  "pr": null
}
```

- `id`: area-prefixed, stable, never reused. Feature zero is `skeleton-00`, the walking skeleton.
- `behavior`: one observable outcome, never a task.
- `parts`: names of parts from `docs/ARCHITECTURE.md` (e.g. `web`, `mac-app`, `api`, `db`, `worker`).
- `test_level`: `unit`, `integration`, `contract`, or `e2e`, whichever level actually proves the behavior.
- `verify`: exact command, runnable from the repo root. Added by start once the stack is known; `null` before that.
- `touches_ui`: true if it changes anything a user sees. UI features need an approved style (see frontend-design).
- `risky`: true if it touches auth, payments, migrations, data deletion, or anything the user named as risky in the plan. Risky PRs need the user's approval to merge.
- `status`: `not_started` → `in_progress` (PR open) → `merged`. Also `blocked` with a `blocked_reason` field.
- A `merged` feature with `verify: null` is existing behavior with no test proving it (usually from catch-up). `/estack:test` reports these as gaps.

## bugs.json

```json
{
  "id": "bug-007",
  "title": "Expired session lands on dashboard instead of login",
  "expected": "302 -> /login",
  "saw": "302 -> /dashboard",
  "repro": "Log in, wait 30 min, reload the page",
  "severity": "high",
  "parts": ["api"],
  "found_by": "you",
  "regression_test": null,
  "status": "open",
  "pr": null
}
```

- `severity`: `critical`, `high`, `medium`, `low`.
- `found_by`: `you`, `test`, `benchmark`, `observe`, `review`, `build-feature`, or `catch-up`.
- `regression_test`: set by fix. A bug cannot be `fixed` without a test that failed before the fix and passes after.
- `status`: `open` → `fixing` (PR open) → `fixed` (merged). Also `wont_fix` only when the user says so.

## Work order

When choosing what to do next (build-feature, progress):
1. `critical` and `high` bugs.
2. The next `not_started` feature whose `depends_on` are all `merged`, in file order.
3. `medium` and `low` bugs, between features.

The user can always override the order.

## Who writes shared files

Only the **main session** writes `features.json`, `bugs.json`, and `PROGRESS.md`, and only on `main` right after a merge (commit message `chore: update status after #<pr>`). Feature and bug PRs contain only code, tests, and docs for that change. Subagents never edit shared files; they report back and the main session records it. This prevents parallel PRs from conflicting on the same lines.

Exception: lessons that become a test, lint rule, or CLAUDE.md rule go in the PR that prompted them.

## Approval tiers (by how hard a mistake is to undo)

| Undo cost | Examples | Rule |
|---|---|---|
| Easy | Editing code and tests on a branch, running checks, local git, opening PRs | Proceed |
| Cleanup | Installing dependencies, pushing branches, merging non-risky PRs once CI and review are green | Proceed, and report it |
| Can't undo | Merging `risky` PRs, deploys, production data, migrations outside local dev, sending messages, spending money, creating repos or accounts, force-push, deleting branches others use | Ask the user first, every time |

Never ask the user to approve something by pasting a secret into chat. Secrets live in `.env` (git-ignored) and GitHub Actions secrets.

## Decision records

`docs/decisions/NNNN-short-title.md`, numbered in order:

```markdown
# NNNN. Use Postgres for the main database

Date: YYYY-MM-DD
Status: accepted   <!-- or: superseded by NNNN -->

## Context
What needed deciding and what constrained it.

## Options
- Postgres: ...
- SQLite: ...

## Decision
Postgres.

## Why
The user's reason, in their words where possible. For experiment-settled choices, what the prototype showed.

## Consequences
What this makes easier, harder, or rules out later.
```

Never edit an accepted record's decision. Supersede it with a new record and link both ways.

## Evidence rules

- Only checks decide "done": tests, linter, type checker, CI, a trace in Grafana, a benchmark run. Never the agent's confidence.
- Tests use specific assertions and never depend on asking a model whether the output is good.
- Write a test that fails before writing the code that makes it pass.
- Never weaken, skip, or delete a test to make it pass. If a test looks wrong, stop and ask.
- If the same failure appears twice, write down the assumption every attempt shared and test that assumption directly before another fix. Stop after about five attempts, record what was tried in `PROGRESS.md`, and ask.

## Subagents

The plugin defines three agents: `feature-builder`, `reviewer`, `prototyper`.

- Run `feature-builder` with worktree isolation so each one has its own copy of the repo and branch.
- Always use `reviewer` for PR review, never the session that wrote the code.
- Use `prototyper` for parallel throwaway experiments (plan) and style prototypes (frontend-design).
- Parallel feature builds happen only when the user passes `--parallel N` or CLAUDE.md sets `max parallel features: N`. Only features with no dependency on each other and no overlapping `parts` run together.
- The main session picks the work, starts agents, merges one PR at a time, updates remaining branches and reruns CI after each merge, and records status.

## Platform rules

- Servers and development infrastructure (backend, database, OpenTelemetry Collector, Grafana stack) always run in Docker.
- Front ends run where their platform requires: web in Docker, Mac apps natively from Xcode.
- Prefer open-source, self-hostable tools over vendor-hosted services. A platform's own free frameworks (SwiftData, CloudKit, Apple's Instruments) are acceptable choices; lay out the trade-off against open-source alternatives and let the user decide.
- OpenTelemetry from the first commit. Development telemetry goes to a local Grafana stack (Tempo, Loki, Prometheus/Mimir, Pyroscope, Grafana).

## Diagrams

Every diagram eStack shows or saves is drawn with the **diagram-design** skill (invoke `/diagram-design`, listed as `diagram-design:diagram-design` when installed as a plugin). Load it with the Skill tool and follow its instructions for the diagram type: architecture for level 1–3 views, sequence for flows, state machine for lifecycles, Gantt or timeline for schedules, and so on.

- **Style**: diagram-design asks for brand colors and fonts on first use in a project. If an accepted "Visual style" decision record exists, answer from it (its colors and type), so diagrams match the product. Otherwise use diagram-design's own setup and save its profile in the repo as it instructs.
- **Where they go**: save rendered diagrams under `docs/diagrams/` (HTML and SVG, plus PNG when diagram-design exports it), named by level and part, e.g. `l2-containers.html`, `l3-api.html`, `flow-sign-in.html`. Link them from `docs/ARCHITECTURE.md`.
- **Mermaid stays as the text source** in `docs/ARCHITECTURE.md`, because GitHub renders it in the browser and it diffs cleanly in PRs. diagram-design can import Mermaid, so redraw from it rather than describing the system twice. When the system changes, update the Mermaid first, then redraw.
- **Status views** (progress): draw the level-2 diagram with each part marked by status (merged, in progress, not started) using diagram-design's annotation or color options, with a legend.
- **If diagram-design isn't installed**, say so once, show the Mermaid diagram instead, and give the install commands: `/plugin marketplace add cathrynlavery/diagram-design` then `/plugin install diagram-design@diagram-design`.

## Talking to the user

Keep updates short. Explain decisions in plain language. When asking a question, give options, a recommended default, and one line on the trade-off.
