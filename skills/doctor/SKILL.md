---
name: doctor
description: >
  This skill should be used when the user runs /estack:doctor, or says "is this repo ready
  for grind", "check the estack setup", or "why are builders slow / stuck on prompts".
  Checks everything eStack needs and reports what's missing. Read-only unless the user
  approves a fix.
metadata:
  version: "1.1.0"
---

# eStack doctor

Check that the repo has everything eStack needs, and say what's missing. Read-only: offer each fix, and apply it only after the user says yes. Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` and `shared/templates.md`.

## Checks

Mark each one `ok`, `missing` or `blocker`, with the fix.

1. **Tools.** `git`, `gh` logged in (`gh auth status`), and `docker` unless the app is local-only.
2. **Files.** `features.json`, `bugs.json`, `AGENTS.md`, `PROGRESS.md`, and `CLAUDE.md` containing `@AGENTS.md`. Missing ones mean the repo was never set up: suggest `/estack:greenfield` or `/estack:brownfield`.
3. **Scripts.** `scripts/start`, `scripts/restart`, `scripts/check` with a `--changed` mode, `scripts/check-trace`, `scripts/setup-worktree`.
4. **Main is green.** `scripts/check` passes on `main`. A failure is a `blocker`.
5. **Branch protection.** `main` requires PRs and CI, with `enforce_admins: true`, so nobody can push to `main` directly, admins and agents included (`gh api repos/{owner}/{repo}/branches/main/protection`). `enforce_admins: false` is a `blocker`.
6. **Permissions.** Each builder session asks for approvals on its own, so a builder that hits a prompt while the user is away waits for hours. In `.claude/settings.json`, `allow` must cover the stack's build, test and lint commands, `scripts/check`, `scripts/check-trace`, `git` and `gh pr create`, and `deny` should block Docker pruning (`docker system|builder|volume|image prune`) so no agent can wipe shared caches.
7. **Docker resources**, if tests run in Docker: `docker info --format '{{.NCPU}} CPUs, {{.MemTotal}} bytes'`. Builders and reviewers need about 2 CPUs and 4 GB each, so compare with `--parallel` (or `max parallel` in `AGENTS.md`, else 2). Raising Docker's resources is the user's setting, and it's often the biggest speedup.
8. **Builder skills.** Each skill listed under "Builder skills" in `AGENTS.md` exists: `estack:` skills in this plugin's `skills/` folder, others installed (`~/.claude/plugins/cache/*/<plugin>/<version>/skills/<skill>/SKILL.md`). A TypeScript project with nothing listed should list `estack:typescript`. A listed `pstack:typescript-best-practices` is `missing`: estack no longer uses it, and `estack:typescript` replaces it.
9. **Models.** Each line under "Models" in `AGENTS.md` names a known role and a model and effort from "Models" in `shared/conventions.md`. A missing section is `missing`: offer the template's lines.

## Fixes

- Missing scripts: propose them from `shared/templates.md`, wrapping the project's existing commands.
- `.claude/settings.json`: show exactly what to add. Never widen `allow` without a yes.
- Branch protection changes repo settings: ask every time.
- Docker resources and missing plugins are the user's to change: say how.
- An old `pstack:typescript-best-practices` line under "Builder skills": offer to replace it with `estack:typescript` (`**/*.ts`, `**/*.tsx`). After a yes, change `AGENTS.md` in a PR (`chore: builder skills`.

## Report

A short table of the checks with their status, blockers first, then the fixes offered.
