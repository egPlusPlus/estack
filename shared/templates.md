# File templates

## docs/PLAN.md

```markdown
# <Project name>

## Problem
Who has it, what they do about it today, and what that costs them.

## Users
Who uses this, and in what situation.

## What we're building
One paragraph.

## Success criteria
How we'll know it worked. Observable, ideally measurable.

## Non-goals
What we're deliberately not building (for now).

## Riskiest assumption
What has to be true for this to work, and how the first features test it.

## Open questions
Anything not yet decided, with who decides.
```

## docs/ARCHITECTURE.md

````markdown
# Architecture

## Level 1: System context
```mermaid
flowchart LR
  user([User]) --> app[<Project>]
  app --> ext[(External service)]
```

## Level 2: Containers
```mermaid
flowchart LR
  mac[Mac app<br/>SwiftUI] -->|HTTPS, OpenAPI| api[API<br/>FastAPI]
  api --> db[(Postgres)]
  mac -. OTLP .-> otel[OTel Collector]
  api -. OTLP .-> otel
  otel --> grafana[Grafana stack]
```

## Level 3: Components
One section per container, added as the code takes shape.

## Parts
| Part id | What it is | Runs in | Decision records |
|---|---|---|---|
| mac-app | Native client | macOS (Xcode) | 0003, 0004 |
| api | Backend API | Docker | 0005 |
| db | Postgres | Docker | 0006 |

## Decisions
Links to every record in docs/decisions/.
````

The part ids in the table are the values used in `features.json` and `bugs.json` `parts` fields.

## PROGRESS.md

```markdown
# Progress

## Current state
What works now, in a few lines.

## Working on
Anything unfinished, and exactly where it stopped.

## Tried and failed
- <approach>: <what happened> (<feature or bug id>)

## Learned
- Facts about the codebase worth knowing next time.

## Next
The single most useful next step.

## Never
- Never edit feature behaviors or verify commands without asking the user.
- Never run migrations or deletes against anything except the local dev database.
```

Keep it under about 60 lines. Overwrite stale content instead of appending.

## CLAUDE.md section

```markdown
## How we work on this project

This project uses the eStack plugin (`estack`). Commands: /estack:plan, /estack:start, /estack:frontend-design, /estack:architecture, /estack:build-feature, /estack:fix, /estack:test, /estack:progress, /estack:benchmark, /estack:profile, /estack:observe, /estack:catch-up, /estack:summarize.

- features.json and bugs.json are the source of truth for work. Only the main session updates their status, on main, after a merge.
- Start of every session: read PROGRESS.md, check open PRs and recent merges, run ./init.sh. If the smoke test fails, fixing it comes first.
- One feature or bug per branch and PR. Write the failing test first.
- Done means: <test command>, <lint command>, <type check command> and the trace check all pass, CI is green, and the reviewer found no proven problems.
- Never weaken or delete a test to make it pass. If a test looks wrong, stop and ask.
- After any correction from the user, record the lesson: a test or lint rule if possible, otherwise a line here or in PROGRESS.md "Never".
- PRs marked risky in features.json, or touching auth, payments, migrations or data deletion, wait for the user's approval to merge.
- max parallel features: 1
```

## init.sh

Adapt to the stack. It must be safe to rerun, never touch production, and exit non-zero on failure.

```bash
#!/usr/bin/env bash
# Fresh checkout -> running, checked app. Safe to rerun. Never touches production.
set -euo pipefail
cd "$(dirname "$0")"

./scripts/check-prereqs.sh             # docker, gh, (xcodebuild) present

[ -f .env ] || cp .env.example .env    # local config, never overwrite

docker compose up -d --wait            # backend, db, collector, grafana stack
# backend only:  docker compose run --rm api <migrate command>   # LOCAL dev db only

# web front end: runs as a compose service above
# mac front end: xcodebuild -project apps/mac/<App>.xcodeproj -scheme <App> -configuration Debug build

./scripts/smoke.sh                     # exercises the walking skeleton
./scripts/check-trace.sh               # trace from that action reached Tempo
echo "init.sh: running, smoke test passed, trace found"
```

## scripts/check-prereqs.sh

Checks each required tool and prints an install hint for anything missing:
- `docker` and `docker compose` (Docker Desktop, or Colima/OrbStack on Mac)
- `gh` and `gh auth status`
- `git`
- For Mac apps: `xcodebuild` and an Xcode version that supports the minimum macOS target
- Language toolchains for the chosen stack

## .claude/settings.json permissions

Adapt patterns to the stack.

```json
{
  "permissions": {
    "allow": [
      "Bash(./init.sh)",
      "Bash(./scripts/*)",
      "Bash(docker compose up:*)",
      "Bash(docker compose ps:*)",
      "Bash(docker compose logs:*)",
      "Bash(git add:*)", "Bash(git commit:*)", "Bash(git diff:*)",
      "Bash(git log:*)", "Bash(git status:*)", "Bash(git switch:*)",
      "Bash(git worktree:*)", "Bash(git fetch:*)", "Bash(git rebase:*)",
      "Bash(gh pr create:*)", "Bash(gh pr view:*)", "Bash(gh pr checks:*)",
      "Bash(gh pr list:*)", "Bash(gh run view:*)"
    ],
    "ask": [
      "Bash(git push:*)",
      "Bash(gh pr merge:*)",
      "Bash(gh repo create:*)",
      "Bash(docker compose down:*)",
      "Edit(.github/**)",
      "Edit(.claude/**)"
    ],
    "deny": [
      "Bash(git push --force:*)",
      "Bash(git push -f:*)",
      "Bash(rm -rf /*)",
      "Read(.env)",
      "Read(.env.*)"
    ]
  }
}
```

Add the stack's test, lint, type-check, build and package-install commands to `allow` (install commands to `ask`), and add `deny` rules for every risky action the user named (production database URLs, deploy commands, scripts that send email or charge money).

`gh pr merge` stays in `ask` at the permission level. The skills merge non-risky PRs after CI and review pass; the user can move it to `allow` once they trust the flow.

## .github/workflows/ci.yml outline

Jobs, each required by branch protection on `main`:
- `lint`: linter and formatter check for each part
- `types`: type checker for each part
- `test`: unit and integration tests (integration uses Testcontainers or Compose services)
- `e2e`: brings up Compose, runs the smoke test, Playwright and/or XCUITest, and the trace check
- `contract`: only if there's an API: spec validation, client freshness, breaking-change check
- `secrets`: secret scan (e.g. gitleaks)
- Mac parts run on a `macos-*` runner; everything else on `ubuntu-latest`

## .github/pull_request_template.md

```markdown
## What
<feature or bug id>: <one line>

## Evidence
- [ ] Failing test written first: <test name>
- [ ] Verify command passes
- [ ] Full suite, lint, types pass
- [ ] Trace check passes
- [ ] Reviewer: no proven problems

## Risky?
<no / yes: why>
```

## renovate.json

```json
{
  "$schema": "https://docs.renovatebot.com/renovate-schema.json",
  "extends": ["config:recommended"],
  "labels": ["dependencies"],
  "prConcurrentLimit": 5
}
```
