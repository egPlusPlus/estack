---
name: doctor
description: >
  This skill should be used when the user runs /estack:doctor, or says "is this repo ready
  for grind", "check the estack setup", or "why are builders slow / stuck on prompts". Checks
  everything eStack needs before a run: tools, files, scripts, a green and fast test suite on
  main, branch protection, permissions, Docker resources, builder skills and models.
  Read-only unless the user approves a fix.
metadata:
  version: "2.0.0"
---

# eStack doctor

Check that the repo has everything eStack needs, and say what's missing. Read-only: offer each fix, and apply it only after the user says yes. Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` and `shared/templates.md`.

## Checks

Mark each one `ok`, `missing` or `blocker`, with the fix. Show blockers and anything under "Models" or "Builder skills" first, so the user sees them before leaving a run alone.

1. **Tools.** `git`, `gh` logged in (`gh auth status`), and `docker` unless the app is local-only.
2. **Files.** `features.json`, `bugs.json`, `AGENTS.md`, `PROGRESS.md`, and `CLAUDE.md` containing `@AGENTS.md`. Missing ones mean the repo was never set up: suggest `/estack:greenfield` or `/estack:brownfield`. `.estack/` is in `.gitignore`.
3. **Scripts.** `scripts/start`, `scripts/restart`, `scripts/check` with a `--changed` mode, `scripts/setup-worktree`. `scripts/check-trace` is expected only when telemetry is on (see "Platform rules" in `shared/conventions.md`); its absence in a local-only app is `ok`.
4. **Main is green.** `scripts/check` passes on `main`. A failure is a `blocker`.
5. **Tests are fast.** Time that `scripts/check` run and compare it with "Test budget" in `AGENTS.md` (default 5 minutes; a missing section is `missing`). Over budget is a `blocker`: every builder pays that wait on every change. Name the slowest tests.
6. **Tests are stable.** Run the e2e or smoke suite three times in a row on `main` (once only if a single run takes over 5 minutes, and say so). Any failure on unchanged code is a flake and a `blocker`: file it as a `high` bug with the run and failure counts. Also check that CI uploads test output when the e2e job fails.
7. **The list is workable.** `features.json` holds only open entries; every entry either describes something a user would notice or has `unblocks`; none has an unanswered product choice outside `blocked_reason`; no `verify` pins an exhaustive shared list. Each miss is `missing`, with the entry id.
8. **Lint ignores agent worktrees.** The linter, formatter and type checker skip `.claude/worktrees/` (and any other worktree folder under the repo), so a builder's checkout can't fail checks on `main`'s.
9. **Branch protection.** `main` requires PRs and CI, with `enforce_admins: true`, so nobody can push to `main` directly, admins and agents included (`gh api repos/{owner}/{repo}/branches/main/protection`). `enforce_admins: false` is a `blocker`. If GitHub answers that the repo's plan doesn't offer protection, mark it `missing`, say that the "never push to `main`" rule then rests on agents following it, and carry on.
10. **Permissions.** Each builder session asks for approvals on its own, so a builder that hits a prompt while the user is away waits for hours. In `.claude/settings.json`, `allow` must cover the stack's build, test and lint commands, `scripts/check`, `git` and `gh pr create`, and `deny` should block Docker pruning (`docker system|builder|volume|image prune`) so no agent can wipe shared caches.
11. **Docker resources**, if tests run in Docker: `docker info --format '{{.NCPU}} CPUs, {{.MemTotal}} bytes'`. Builders and reviewers need about 2 CPUs and 4 GB each, so compare with `--parallel` (or `max parallel` in `AGENTS.md`, else 1). Raising Docker's resources is the user's setting.
12. **Builder skills.** Each skill listed under "Builder skills" in `AGENTS.md` exists: `estack:` skills in this plugin's `skills/` folder, others installed (`~/.claude/plugins/cache/*/<plugin>/<version>/skills/<skill>/SKILL.md`). A TypeScript project with nothing listed should list `estack:typescript`. A listed `pstack:typescript-best-practices` is `missing`: estack no longer uses it, and `estack:typescript` replaces it.
13. **Models.** Each line under "Models" in `AGENTS.md` names a known role and a model and effort from "Models" in `shared/conventions.md`. A missing section is `missing`: offer the template's lines.

## Fixes

- Missing scripts: propose them from `shared/templates.md`, wrapping the project's existing commands.
- A slow or flaky suite: don't fix it here. It becomes the first item for `/estack:grind` or `/estack:harden`, ahead of everything else.
- `.claude/settings.json`: show exactly what to add. Never widen `allow` without a yes.
- Branch protection changes repo settings: ask every time.
- Docker resources and missing plugins are the user's to change: say how.
- An old `pstack:typescript-best-practices` line under "Builder skills": offer to replace it with `estack:typescript` (`**/*.ts`, `**/*.tsx`). After a yes, change `AGENTS.md` in a PR (`chore: builder skills`).

## Report

A short table of the checks with their status, blockers first, then the fixes offered.
