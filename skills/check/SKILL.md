---
name: check
description: >
  This skill should be used when the user runs /estack:check, optionally with a repo, a
  requirement id or a task id, or says "run all the checks", "is everything still passing",
  "verify the repos", or "run the tests everywhere". Runs each repo's check script, the
  tracking-file check, each requirement's named checks from enforced_by, and the security
  violations, then records proof on tests, drops stale proof, and files bugs for what broke
  or for tests that a violation got past.
metadata:
  version: "5.0.0"
---

# eStack check

Run what can be run, and write down what it proved. Outside harden and adopt, this is the only way `proven` is set on `tests`.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` ("Enforcement", "Stale proof", "Violations").

## 1. Scope

- No argument: every repo in `AGENTS.md`, on the branch it is on now, and every requirement.
- A repo: that repo, and the requirements in it.
- A requirement id: the repos in its `repos`, and its named checks.
- A task id: the repos it touches, on its `branches`, the named checks of the requirements it serves, and for a `fix`, its bug's `regression_test`.

Say which branch each repo is on before running: a result is about that branch only. Proof is recorded only from main.

## 2. Run

1. For each repo, in dependency order: `scripts/check`. Independent repos run in parallel. Long runs go in the background.
2. `scripts/estack files`.
3. Each in-scope requirement's named checks (the `run` of each `test` and `measurement` in `enforced_by`) and each in-scope `regression_test`, unless `scripts/check` already ran that exact command.
4. `scripts/estack violations --security`, every time. With a requirement id, also `scripts/estack violations <id>`.

If a repo has no `scripts/check`, say so and offer to write one from the template; don't guess at commands.

Never change code, a test, a check or a violation patch to get a pass. A check that can't run on this machine is a skip, with why. A test that passes and fails on the same code is a flake: don't rerun it until it passes.

## 3. Record

- A named check that passed on main, for a requirement that has landed (`tests_pass` or `proven` on `tests`): that requirement's `proof.tests` = today's date, the commit per repo, `by: check`, and `status.tests: proven`.
- A named check that failed for a requirement that was `proven` there: that place back to `tests_pass`, its proof cleared, and a bug (`breaks` the requirement, `found_by: check`, `saw` with the failing test and its output, severity `high`).
- Then `scripts/estack files --drop-stale`. For each place it dropped: on `tests`, run the named check now and record it as above; on a `reach: agent` place, say it needs running there again; on a `reach: user` place, add a `chore` task serving that requirement, with a `review` (`kind: try`, `state: pending`) whose `unsure` lists what changed since the old commit (see "Stale proof"). A `SKIPPED` line about a commit that isn't in this copy of a repo means staleness couldn't be told: report it and change nothing.
- A violation that survived: a `high` bug against the requirement ("test for <requirement> does not catch <patch>"), `found_by: check`. A `BROKEN` patch: say so; the reviewer writes it again.
- Any other failure: a bug, unless one already covers it; then add to that one.
- A flake: a `high` bug with the test, runs and failures.

Then run `scripts/estack files` once more, and commit if the home is a git repo (`chore: status <ids>`).

## 4. Report

One table: repo, branch, result (pass, fail, skipped), and how long it took. Then:
- What failed, with the first useful lines of output and the bug id filed.
- What was skipped and why.
- The violations: killed, survived, broken.
- How many requirements are unenforced, what stale proof was dropped, and which requirements have a test but no violations (a test nobody has tried to fool).
- How many are `tests_pass` but have never been shown to hold in a place they must work in. A green table is not "everything works": say what the checks can't see.

Fix nothing here unless the user asks.
