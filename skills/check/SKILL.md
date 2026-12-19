---
name: check
description: >
  This skill should be used when the user runs /estack:check, optionally with a repo or an
  id, or says "run all the checks", "is everything still passing", "verify the repos", or
  "run the tests everywhere". Runs each repo's check script and the entries' verify commands,
  and records the result against the features and bugs they prove.
metadata:
  version: "1.0.0"
---

# eStack check

Run what can be run, and write down what it proved. This is the only way `proven.tests` is set outside harden.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`.

## 1. Scope

- No argument: every repo in `AGENTS.md`, on the branch it is on now.
- A repo: that repo.
- An id: the repos that entry touches, on its `branches`, and its `verify` or `regression_test` commands.

Say which branch each repo is on before running: a result is about that branch only. Results on a branch other than main are recorded only for entries whose `branches` name it.

## 2. Run

For each repo, in dependency order: `scripts/check`, then each `verify` and `regression_test` command of the entries in scope that the script didn't already run. Independent repos run in parallel. Long runs go in the background.

If a repo has no `scripts/check`, say so and offer to write one from the template; don't guess at commands.

Never change code, a test or a check to get a pass. A check that can't run on this machine is a skip, with why. A test that passes and fails on the same code is a flake: don't rerun it until it passes.

## 3. Record

- A `verify` command that passed on main: `proven.tests` gets today's date. If every place in `prove_on` now has a date, `status: proven`.
- A `verify` command that failed for an entry that was `tests_pass` or `proven`: clear `proven.tests`, set the status back to `tests_pass`, and file a bug (`found_by: check`, `saw` with the failing test and its output, severity `high`).
- Any other failure: a bug, unless one already covers it; then add to that one.
- A flake: a `high` bug with the test, runs and failures.
- Entries with `verify: null`: nothing is recorded. Count them.

## 4. Report

One table: repo, branch, result (pass, fail, skipped), and how long it took. Then:
- What failed, with the first useful lines of output and the bug id filed.
- What was skipped and why.
- How many entries have no test at all, and how many are `tests_pass` but have never run in a place they must work in. A green table is not "everything works": say what the checks can't see.

Fix nothing here unless the user asks.
