---
name: brownfield
description: >
  This skill should be used when the user runs /estack:brownfield, or says "set up estack on
  this repo", "adopt this existing project", or "catch up on this codebase". Reads an existing
  project, records what it does in the README and its open work and bugs in the lists, and
  adds what eStack needs without disturbing how the project already runs.
metadata:
  version: "2.0.0"
---

# eStack brownfield

Bring an existing project into eStack. Reconstruct from evidence, mark guesses, confirm with the user, and add only what eStack needs. Never rewrite the existing setup; propose changes as features instead.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`, `shared/templates.md` and `shared/observability.md`.

If `features.json` already exists, this is a refresh: compare it with the repo, report what drifted, and update only with the user's approval.

## 1. Read

Use parallel subagents for large repos, one per area. Read:
- README, docs, any `AGENTS.md` or `CLAUDE.md`.
- Build, compose and CI files: the parts, the stack, how it runs, and whether it's local-only.
- Entry points, routes or screens, data models.
- Tests: what exists and whether it passes (run it).
- Git history, open branches, and GitHub issues and PRs if available.
- `TODO`, `FIXME` and `HACK` comments.

Try to run it the way its docs say. Note what works.

If architecture or design docs describe work that isn't built yet, don't turn them into entries here: mention them in step 4 and offer `/estack:plan` after landing.

## 2. Record

Mark anything inferred with `"inferred": true` (JSON) or `(inferred)` (Markdown).
- The README's feature section: existing behaviors, one line per capability, grouped by area (see "Where the record lives" in `shared/conventions.md`). Propose it; keep the project's README otherwise as it is. Note which behaviors no test proves, for the gap report.
- `features.json`: open work only. Half-built work from branches becomes `prototyped` with its existing branch name in `branch`; planned work from issues and TODOs is proposed as `not_started` and added only if the user wants it in the list.
- `bugs.json`: open bug issues, failing tests and clear defects, with `found_by: brownfield` and the evidence.
- `PROGRESS.md` and `AGENTS.md` from the templates, with "Builder skills" filled as `shared/templates.md` describes. If a `CLAUDE.md` exists, keep it and add `@AGENTS.md` as its first line; propose moving its rules into `AGENTS.md` (only with the user's approval). Otherwise create `CLAUDE.md` containing only `@AGENTS.md`.

## 3. Add what eStack needs

Without changing how the app already runs:
- `scripts/start`, `scripts/restart`, `scripts/check` (with `--changed`) and `scripts/setup-worktree`, wrapping the project's existing commands. `.estack/` in `.gitignore`.
- A "Test budget" in `AGENTS.md`, from how long the checks take today.
- Telemetry only where "Platform rules" in `shared/conventions.md` calls for it (the app has a server, or the user asks): `compose.observability.yaml` as a separate file if there isn't an observability stack already, and `scripts/check-trace`.

## 4. Confirm, in one round

Show a short summary and ask: is the feature list right, what order should the not-started work go in, and which areas are risky?

## 5. Gap report

List gaps by layer, most costly first (don't fix anything directly). These are suggestions: each becomes a `not_started` entry only if the user picks it, and one no user would notice names what it unblocks.
1. **Code**: unvalidated input at boundaries, weak types and tangled parts in risky areas, invalid states that can be represented.
2. **Static checks**: missing or failing tests on risky behavior, a slow or flaky suite, lint and type checks that are off or loose, no CI, no secret scan.
3. **Telemetry**, for apps with a server: no OpenTelemetry, no trace check.
Secrets committed to the repo are urgent: tell the user to rotate them.

## 6. Land

On branch `chore/estack`, commit the new files (this setup PR is the one time `features.json`, `bugs.json` and `PROGRESS.md` are written off `main`) and open a PR. Merge only after the user's yes, since it changes how the repo is worked on.

## Finish

Tell the user: what the project is, how many capabilities the README now lists (and how many no test proves), open bugs, the top three gaps, the `/estack:doctor` results, and the next command (usually `/estack:harden` on the riskiest untested area, or `/estack:build <feature>` for new work).
