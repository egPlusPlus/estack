---
name: build-feature
description: >
  This skill should be used when the user runs /estack:build-feature, optionally with a
  feature id or --parallel N, or says "build the next feature", "keep going", "work through
  the features", or "build the login feature". Builds each feature test-first in its own branch and
  pull request, splits features that are too big, gets an independent review, and merges
  when CI passes.
metadata:
  version: "0.4.0"
---

# eStack build feature

Build features from `features.json`, one branch and PR each, tests first.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` and `shared/observability.md`.

Arguments:
- A feature id: build that feature only.
- No id: work through the queue in the order `shared/conventions.md` defines (high bugs are handled by `/estack:fix`; mention them if present).
- `--parallel N`: build up to N eligible features at once. Default comes from `max parallel features` in CLAUDE.md, else 1.

## 1. Orient (main session)

1. If `features.json` is missing, tell the user to run `/estack:plan` (new project) or `/estack:catch-up` (existing repo) and stop.
2. Read `PROGRESS.md`, `features.json`, `bugs.json`, recent merges (`git log`), and open PRs (`gh pr list`).
3. `git switch main && git pull`, then run `./init.sh`. If the smoke test or trace check fails, that is the first job: fix it on its own branch and PR before any feature.
4. If any `critical` or `high` bugs are open, tell the user and suggest `/estack:fix` first, unless they named a feature.

## 2. Pick

1. The named feature, or the next `not_started` feature whose `depends_on` are all `merged`. Skip blocked features; if only blocked ones remain, report what each waits for and stop.
2. If a picked feature has `touches_ui: true` and there's no accepted "Visual style" decision record, skip it and tell the user to run `/estack:frontend-design`.
3. For parallel runs, pick up to N features with no dependency between them and no overlapping `parts`.

## 3. Size check

A feature is too big if any of these is true:
- It touches more than two parts.
- Its behavior needs more than one verify command to prove.
- It would likely produce a PR larger than about 400 changed lines of non-generated code.

If too big, propose a split into smaller features (ids, behaviors, parts, dependencies) and **wait for the user's approval** before the main session updates `features.json`. Then pick again.

## 4. Build (one feature)

For one feature, do this directly. For parallel features, start one `feature-builder` subagent per feature with worktree isolation, passing the feature entry, the relevant PROGRESS.md lines, and these steps.

1. Branch `feat/<id>` from up-to-date `main`.
2. **Test first.** Write the tests at the feature's `test_level` behind its `verify` command. Specific assertions; no model judgment. Run them and confirm they fail for the right reason (missing behavior, not a typo).
3. **Implement.** Change only what this feature needs. Add tracing for any new request path, job or user action. Note unrelated problems for the main session instead of fixing them.
4. **Verify**, in order: the `verify` command, the full test suite, lint, type checks, `scripts/check-trace.sh` for the feature's action, and the contract checks if the API changed.
5. **Stop rules.** On a repeated failure, write down the shared assumption and test it directly. After about five attempts, stop: push the branch as a draft PR, and report what was tried and what was seen.
6. Commit with `feat(<id>): <behavior>`, push, and open a PR using the template. Link the feature id. If any lesson came up (a correction, a repeated mistake), add the test, lint rule or CLAUDE.md line to this PR.

## 5. Review

Start a `reviewer` subagent on the PR, with the feature entry and the PR number. It reports only problems it proved by running something. Fix proven problems on the branch, push, and review again until clean. If the reviewer and builder disagree twice on the same point, stop and ask the user.

## 6. Merge (main session, one PR at a time)

1. Wait for CI to pass (`gh pr checks --watch`).
2. If the feature is `risky`, or the diff touches auth, payments, migrations or data deletion, stop and ask the user to approve the merge. Otherwise merge (`gh pr merge --squash --delete-branch`).
3. After each merge in a parallel run, update the remaining branches onto the new `main` and let CI rerun before merging the next.
4. On `main`, update `features.json` (`status: merged`, `pr`), add any bugs found along the way to `bugs.json` (`found_by: build-feature` or `review`), and update `PROGRESS.md`. Commit `chore: update status after #<pr>` and push.

## 7. Continue or stop

- With a named feature: stop after it merges.
- Without one: continue to the next eligible feature. Stop when the queue is empty, only blocked or UI-gated features remain, a risky merge awaits approval, or a stop rule fired.

Report in a few lines: what merged (with PR links), what's waiting on the user, and what's next.
