# Templates

Adapt each to the stack. Keep them short.

## AGENTS.md

```markdown
# <Project>

<One line: what it is and who it's for.>

## Commands
- Start: `scripts/start`   Restart: `scripts/restart [service]`
- All checks: `scripts/check`   <Trace check: `scripts/check-trace`, only if telemetry is on>

## Test budget
- `scripts/check`: 5 minutes
- e2e: 10 minutes

## Grind
- max parallel: 1

## Approvals
- <Standing approvals only the user writes, such as `risky merges: after a clean review and green CI`. Agents read this section and never edit it.>

## Models
- builder: opus medium
- reviewer: opus medium
- tests: opus medium
- pieces: sonnet medium
- research: sonnet low

## Builder skills
- <plugin:skill each builder reads before writing code, and the file pattern it applies to. For TypeScript: `estack:typescript` (`**/*.ts`, `**/*.tsx`).>

## Rules code can't enforce
- <Only lines that a type, lint rule or test can't hold. Each says why.>
```

`CLAUDE.md` contains only `@AGENTS.md`.

Write the "Models" lines as shown: they're the defaults in "Models" in `shared/conventions.md`, written out so the user can see and change them.

Under "Builder skills", list `estack:typescript` for a TypeScript project. Add other plugins' skills only if the user asks for them and they're installed.

When a lesson comes up, add a line here when a type can't hold it and a check would cost more than it saves (see "Where a fix goes" and "What a new check costs" in `shared/conventions.md`). A line here is a real fix, not a stopgap. Delete lines that code or checks now enforce.

## PROGRESS.md

```markdown
# Progress

## Now
What works, in a few lines.

## In flight
Branches and PRs, and exactly where each stopped.

## Tried and failed
- <approach>: <what happened> (<id>)

## Hotspots
Only when grind runs more than one builder: files that cause merge conflicts. Items that share one run one after another.

## Decided while you were away
- <decision> (<PR link>). Only after a `--figure-it-out` run; clear once reviewed.

## Next
The single most useful next step.
```

## scripts/start

Brings everything up from a fresh checkout. Safe to rerun. Never touches production. Exits non-zero on failure.

```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || cp .env.example .env                             # never overwrite
# only if telemetry is on:  docker compose -f compose.observability.yaml up -d --wait
# servers:     docker compose up -d --wait
# local apps:  (cd apps/<app> && npm run dev) &   or the platform's run command
# then wait for the health check and print the app URL (and Grafana's, if telemetry is on)
```

## scripts/restart

`scripts/restart` restarts the app's parts; `scripts/restart <service>` restarts one. Where there's an observability container, it never restarts it unless asked (`--all`), so history and dashboards stay up. Waits for health checks before exiting.

## scripts/check

Two modes. CI runs the full mode, so local and CI can't disagree.

- `scripts/check` (full): format check, lint and type check **in parallel**, each with its cache on (`eslint --cache`, `tsc --incremental`, ruff's and mypy's caches, and so on). If all three pass, run every test. Fail if anything fails, and print which step failed and how long each took. Tests run after the static checks, not alongside them. The test runner has a hard time limit set from the test budget in `AGENTS.md`, so a hung or slow suite fails instead of drifting. Lint, format and type checks ignore agent worktrees (`.claude/worktrees/`).
- `scripts/check --changed`: the same static checks on files changed since `origin/main`, then only the tests affected by those changes (`vitest --changed origin/main`, `playwright test --only-changed=origin/main`, `pytest --testmon`, or the stack's equivalent). For use while working; never the last check before a PR.

## scripts/setup-worktree

Makes a fresh worktree ready to build in, fast. Install dependencies from the local cache instead of downloading them again: `npm ci --prefer-offline --no-audit --no-fund`, `pnpm install --frozen-lockfile --prefer-offline`, `uv sync` (cached by default), or the stack's equivalent. Never copy `.env` files; the app reads config the same way it does on `main`.

## compose.observability.yaml

Only when telemetry is on.

```yaml
services:
  otel-lgtm:
    image: grafana/otel-lgtm:<pinned version>
    ports: ["3000:3000", "4317:4317", "4318:4318"]
    volumes: ["otel-lgtm-data:/data", "./ops/grafana/dashboards:/otel-lgtm/dashboards:ro"]
volumes:
  otel-lgtm-data:
```

Check the image's docs for its data and provisioning paths before writing this.

## Strict defaults (greenfield)

The easy thing should be the right thing from the first commit:
- **Types**: the strictest practical setting (TypeScript `strict` plus `noUncheckedIndexedAccess` and `exactOptionalPropertyTypes`; mypy or pyright `strict`; Swift warnings as errors).
- **Lint**: the language's recommended preset plus its security rules; ban `any`/untyped escapes and disabled-rule comments without a reason.
- **Boundaries**: validate all outside input (HTTP, IPC, files, model output) at the edge with a schema library (zod, pydantic) into typed values.
- **CI**: `.github/workflows/ci.yml` runs `scripts/check`, the e2e smoke test, a secret scan (gitleaks), and `scripts/check-trace` if telemetry is on. Each job has `timeout-minutes` from the test budget, and the e2e job uploads its test output and traces when it fails. Branch protection requires it on `main`.
- **No speculative code**: nothing is built ahead of a screen or flow that uses it.

## .claude/settings.json

```json
{
  "permissions": {
    "allow": [
      "Bash(scripts/*)",
      "Bash(docker compose ps:*)", "Bash(docker compose logs:*)", "Bash(docker stats:*)",
      "Bash(git add:*)", "Bash(git commit:*)", "Bash(git diff:*)", "Bash(git log:*)",
      "Bash(git status:*)", "Bash(git switch:*)", "Bash(git worktree:*)", "Bash(git fetch:*)",
      "Bash(gh pr create:*)", "Bash(gh pr view:*)", "Bash(gh pr checks:*)", "Bash(gh pr list:*)",
      "Bash(gh pr update-branch:*)", "Bash(git push:*)", "Bash(gh pr merge:*)"
    ],
    "ask": [ "Bash(gh repo create:*)", "Edit(.github/**)", "Edit(.claude/**)"],
    "deny": ["Bash(git push --force:*)", "Bash(git push -f:*)", "Read(.env)", "Read(.env.*)",
             "Bash(docker system prune:*)", "Bash(docker builder prune:*)", "Bash(docker volume prune:*)", "Bash(docker image prune:*)"]
  }
}
```

`git push` and `gh pr merge` are allowed because the approval tiers let non-risky merges and status PRs proceed; the skills ask before risky merges. Move them to `ask` if you want to approve each one.

Add the stack's test, lint and build commands to `allow`, install commands to `ask`, and a `deny` rule for every risky action the user named.

## .github/pull_request_template.md

```markdown
## What
<id>: <one line>

## Evidence
- [ ] Tests fail without the change, pass with it: <test names>
- [ ] `scripts/check` and the verify command pass, inside the test budget
- [ ] Ran for real: <what was run as a user would; what only ran against mocks>
- [ ] Trace check passes <only if telemetry is on>
- [ ] Reviewer (not the author): no proven problems <only for risky changes and hardened PRs>
- [ ] README feature line added or updated <for a new capability>

## Where fixes landed
Code: <types/invariants added>  Checks: <tests/lint rules added>  Prose: <lines added, and why code couldn't hold them>

## Decisions made without you
<Only with --figure-it-out. For each: the question, the options, what each throwaway prototype showed, the pick, and how to reverse it. Otherwise "none".>

## Risky?
<no / yes: why>
```
