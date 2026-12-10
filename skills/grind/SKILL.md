---
name: grind
description: >
  This skill should be used when the user runs /estack:grind, optionally with ids,
  --parallel N or --figure-it-out, or says "work through the features", "keep going", "grind through the
  backlog", or "build the next features". Runs builder subagents on items from features.json
  and bugs.json, has a separate reviewer agent check each one, and merges when CI passes.
metadata:
  version: "1.2.0"
---

# eStack grind

Work through `features.json` and `bugs.json` with subagents. Agents never check their own work: builders build, a fresh `reviewer` reviews, CI decides, and only the main session merges.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`.

Arguments: ids to work on (default: the work order in `shared/conventions.md`), `--parallel N` (default: `max parallel` in `AGENTS.md`, else 2), `--figure-it-out` (see below).

## --figure-it-out

For long runs while the user is away. Without it, grind stops and asks whenever a decision is the user's. With it:

**Decide by experiment when an experiment can settle it.** A choice qualifies only if a throwaway prototype can answer it with something measured or observed: which library handles the data size, which approach passes the tests, whether an API supports what's needed, which of two designs the reviewer and builder disagree on actually works. Then:
1. Build one throwaway prototype per option, in parallel, in a temporary directory outside the repo (never in a worktree or branch). Timebox each to about 15 minutes and the smallest code that answers the question.
2. Pick the option the evidence supports. If the evidence doesn't separate them, pick the simpler one that is easier to undo.
3. Record the decision (below) and continue.

**Never decide, even with the flag:**
- Product or preference questions no experiment settles (what the feature should do, naming, look and feel, scope).
- Anything in the "Can't undo" approval tier: risky merges, deploys, production data, migrations outside local dev, spending money, sending messages, repo settings.
- Changing a feature's `behavior`, or deleting or weakening a test.

For those, set the item to `blocked` with the question as `blocked_reason`, and move on to the next item instead of stopping. Splits of too-big features are allowed: record the split and continue.

**Record every decision** so the user can review and reverse it:
- In the PR, under "Decisions made without you": the question, the options, what each prototype showed, the pick, and how to reverse it.
- In `PROGRESS.md`, under "Decided while you were away": one line per decision with its PR link.
- Blocked entries that a decision unblocks go back to `not_started`.

The final report lists decisions first, then what's blocked waiting on the user.

## 1. Orient

1. `git switch main && git pull`. Read `PROGRESS.md`, `features.json`, `bugs.json` and open PRs.
2. Run `scripts/check`. If it fails on `main`, fixing that is the first item.
3. Check that branch protection requires PRs and CI on `main`, with `enforce_admins: false` (`gh api repos/{owner}/{repo}/branches/main/protection`). If not, tell the user once and offer to set it (ask first).

## 2. Pick

Up to N items in work order, skipping `blocked` ones and anything whose `depends_on` isn't `merged`. `in_review` items with an open PR go straight to review and merge (steps 4–5); they don't need a builder. Run items in parallel only if they don't depend on each other and are unlikely to touch the same files; otherwise run them one after another.

A feature is too big only if it needs more than one verify command: that's more than one behavior. Propose a split and wait for the user before editing `features.json` (with `--figure-it-out`, make the split, record it, and continue). Line count is not a reason to split.

## 3. Build

Start one `builder` agent per item, each in its own worktree, with the entry, the relevant `PROGRESS.md` lines, the check commands, and whether `--figure-it-out` is on. What it does:
- `not_started` feature: builds it test-first on `feat/<id>`, following the harden layers (code, then checks, then prose).
- `prototyped` feature: branches `feat/<id>` off the entry's `branch` and hardens it, the same way `/estack:harden` does.
- Bug: reproduces it with a failing test on `fix/<id>`, then fixes it.

Builders open a PR and report back. They never merge or edit the shared files.

## 4. Review

For each PR, start a separate `reviewer` agent: never the builder that wrote it, and never this session if it wrote code. Send proven problems back to the same builder (by `SendMessage`) to fix, then review again. If builder and reviewer disagree twice on the same point, ask the user, or with `--figure-it-out`, settle it by experiment if one can (see above); otherwise mark the item `blocked` and move on.

## 5. Merge (main session, one at a time)

1. Wait for CI (`gh pr checks --watch`).
2. `risky`, or touches auth, payments, migrations, data deletion or secrets: ask the user. Otherwise `gh pr merge --squash --delete-branch`.
3. After each merge, update the other open PRs with `gh pr update-branch <n>` (a merge, never a rebase or force-push) and let CI rerun before merging the next. Delete the `proto/<id>` branch of anything that merged.
4. On `main`, update statuses (`merged`, `fixed`, `pr`, `verify`, `regression_test`), record bugs that builders or reviewers found (`found_by: grind` or `review`), add any lesson at the highest layer that holds it, update `PROGRESS.md`, and commit `chore: status <ids>`.

## 6. Continue or stop

Continue with the next items until the list is empty, only blocked items remain, a risky merge awaits approval (with `--figure-it-out`, leave it waiting and continue with other items), or a stop rule fired (about five failed attempts on one item). When a stop rule fires, set that item to `blocked` with the reason and move on.

## Report

A short status table: each item worked on, its result (merged, waiting on you, stopped and why), and PR links. Then counts of what's left (`not_started`, `prototyped`, open bugs by severity) and the next item in order.
