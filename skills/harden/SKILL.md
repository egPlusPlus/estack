---
name: harden
description: >
  This skill should be used when the user runs /estack:harden with an optional branch,
  task id, requirement id or bug id, or says "harden this", "make this production ready",
  "add tests for this requirement", "turn the experiment into a real feature", or "fix
  bug-007 properly". Works from the requirement's statement and options and the guarantees
  that apply, writes the tests first and sees them fail, then strengthens the change in
  order: code (types, invariants, boundaries), then static checks (tests recorded in
  enforced_by, lint rules), then minimal prose. Ends
  with a review by a different agent, whose violation patches must all be caught, before
  anything lands.
metadata:
  version: "5.0.0"
---

# eStack harden

Make one task solid enough to land, and move the requirements it serves up the enforcement levels. Fix problems at the highest layer that can hold them (see "Where a fix goes" in `shared/conventions.md`).

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`, `shared/principles.md` and `shared/templates.md`.

## 1. Scope

- A task id: its `branches` if it has any; otherwise main.
- A requirement id: the code behind it on main, for a requirement that has landed but nothing enforces. Add a `chore` task titled "Harden <name>" that serves it (the product doesn't change; what holds it does), and use that.
- A branch: find its task by `branches`, or by the task id in a `proto/<task id>`, `feat/<task id>` or `fix/<task id>` name.
- A bug id: use its `fix` task, or add one (`type: fix`, `bug` naming it, serving the requirement in `breaks`). Reproduce the bug first by following `repro`, then write a test that fails because of the bug before changing any code. If no test can reach it (a feel, a real device), say so and plan a `review` instead of pretending.
- No argument: the current branch if it isn't main; otherwise the first item in work order. If there's none, ask.

Stop before starting if the task has a `hold`, or its prototype's review is `pending` or `failed`: hardening something the user hasn't accepted wastes the work. Say which, and offer `/estack:review`.

Work on `feat/<task id>` (or `fix/<task id>`) in each repo the task touches, created from the task's branch there if it has one, otherwise from main. Record them in `branches`. Never land a `proto/` branch.

## 2. Inventory

1. For each requirement the task serves, take its `statement` and `options` as written: every option needs covering. Add every nonfunctional requirement whose `applies_to` is `"all"` or names one of them. From these, state the invariants (what must always be true) and how it can fail: bad input, a peer that misbehaves or disappears, timeouts, concurrency, empty and huge data.
2. Find the tests that cover it now, in every repo, starting from `enforced_by`. Run them. Hold each to the two edits in "Tests prove behavior" (`shared/principles.md`): break the requirement in a scratch change and confirm a test fails; change only the internals and confirm none does. Undo both.
3. List the `PROTO:` shortcuts, and any unchecked casts, unvalidated input, swallowed errors or duplicated logic in the diff.
4. Split what a check can prove from what only a place can show. Try hard to move things into the first group: a pure function pulled out of a view, a recorded input replayed in a test, a measurement with a limit.

Show the user the inventory in a few lines before changing anything.

## 3. Tests first

Write the tests before the code they hold, so they say what the requirement says and not what the code happens to do. A test written after the code tends to pass for the code's reasons; the review then spends its rounds finding the difference.

1. **For a `security` requirement, the reviewer goes first.** Start a `reviewer` agent with a "violations only" brief: the requirements, the code as it stands, a scratch folder. It writes its violations from the wording and reports each with one line saying what it breaks. File the patches in `violations/<requirement id>/` unchanged. These are what the tests must catch. Do the same for any other requirement when the user asks. A patch made against code this task is about to move will stop applying; keep its one-line description as the thing to catch, and the reviewer writes it again in step 5.
2. **Write the tests from the statement, the options and the invariants in the inventory.** Take every expected value from the requirement. Do not read the implementation to choose one. Where the logic has no interface a test can call yet (a prototype's rules inside a view), write the interface first with a body that is plainly wrong: it returns the wrong value or does nothing.
3. **See each test fail, for the right reason.** Run it against the stub, or for landed code against a scratch change that breaks the requirement. A compile error or a crash in setup is not a failing test. Record nothing in `enforced_by` yet.
4. **Then make them pass** in step 4, by moving the prototype's logic behind the interface or writing the code. Do not change a test to make it pass. If the accepted prototype does something the requirement's wording does not say, stop and ask which is right, and record the answer on the requirement in the user's words.

A bug fix already works this way (the failing test in "Scope"). What only a place can show has no test to write first: plan its `review` instead. A lint or source rule is written with the code it guards.

## 4. Strengthen and check

- Fix each problem at the highest layer that holds it: code first (validated types at boundaries, invariants, invalid states unrepresentable, narrow interfaces), then static checks (tests that fail without the change, property tests for the invariants, a lint rule for any mistake pattern), then prose only for what neither can hold, saying why.
- The tests from step 3 now pass, unchanged. A test added in this step (a case the code turned up, a property test) is still written from the requirement's wording, with specific assertions, and seen to fail without the change.
- Record each new test in the requirement's `enforced_by` as it is written: `level: test` with `repo`, `path`, `name` and `run`; for a numeric guarantee, a `measurement` with its `limit`. Moving a requirement up the levels is the point (see "Enforcement").
- Remove every `PROTO:` comment by fixing what it marks.
- Across repos, work in dependency order, and keep each repo building against the others' branches at every step.
- While working, run `scripts/check --changed` (or the changed tests directly) and the named checks. A test that passes and fails on the same code is a flake: file it, don't rerun it into passing.
- Never weaken, skip or delete a test. If one looks wrong, stop and ask.
- Formal verification (TLA+, a model checker) only for concurrency or state protocols where a bug would be costly, and only after the user agrees.

Before step 5, the full `scripts/check` and the named checks of every requirement the task serves must pass in every repo it touches, and `scripts/estack files` must pass. Say what couldn't run and why.

## 5. Review

1. Commit `feat(<task id>): <title>` or `fix(<task id>): <title>` in each repo and push the branches. Where a repo lands by pull request, open one with the change description from the template.
2. Start a `reviewer` agent on the reviewer line's model and effort (see "Models" in `shared/conventions.md`). Give it the task, the requirements it serves (statement, options, enforced_by), the guarantees that apply, the bug's fields for a fix, per repo the path, branch and base, and a scratch folder. Never review your own change.
3. The reviewer writes violations from the requirements' wording before reading the tests, and reports their paths. Tell it which were written first in step 3, so it rewrites the ones that no longer apply and adds only what they miss. Copy each patch as it is to `violations/<requirement id>/` in the home. Never write or edit a violation yourself: one from the test's author only breaks what the test already checks.
4. Run `scripts/estack violations <requirement ids>`. It tests what is checked out in each repo's folder, so the `feat/<task id>` or `fix/<task id>` branch must be checked out there when it runs. A survivor means the test is hollow: fix the test, never the patch, and review again. A `BROKEN` patch goes back to the reviewer to write again from the requirement.
5. Fix what the reviewer proves, push, and review again until it's clean. If you and the reviewer disagree twice on the same point, ask the user. File its unproven concerns as low, unconfirmed bugs.

## 6. Land and record

Follow "Landing work" in `shared/conventions.md`. Then:
- The task `done`, and a bug `fixed` with its `regression_test`.
- Each requirement it serves raised to `tests_pass` in every place that was below it; a place already `proven` is left to "Stale proof". A new option joins `options` now. Once its named checks pass on main, `tests` becomes `proven` with `proof` = today's date, the landed commit per repo, `by: check`.
- For each other place: if agents can reach it, run it there and record `proven` with `by: agent`, and what ran in `PROGRESS.md`. If only the user can, write a fresh `review` on the task (`kind: try`, `state: pending`, `where` with the landed commit); the task stays until they answer. A `passed` review of the prototype doesn't carry over, so move it to `history`. If the place isn't available at all (no such machine), it stays `tests_pass`: say so.
- Closing the task never sets `proven` by itself. Clear the task out once nothing is pending (see "tasks.json").
- Run `scripts/estack files`, then update `PROGRESS.md`.

## Finish

Report: what was weak, what landed in each layer, the tests added and the enforcement level each requirement now has, the violations written and killed, where it landed, what the checks couldn't prove and where it has still never run, and what is waiting on the user to try.
