---
name: harden
description: >
  This skill should be used when the user runs /estack:harden with an optional branch,
  feature id or bug id, or says "harden this", "make this production ready", "add tests for
  this feature", or "fix bug-007 properly". Finds what the change does and which tests exist,
  then strengthens it in order: code (types, invariants, boundaries), then static checks
  (tests, lint rules, verification), then minimal prose. Ends with an independently
  reviewed PR.
metadata:
  version: "1.0.0"
---

# eStack harden

Make one feature or bug fix solid enough to merge. Fix problems at the highest layer that can hold them (see "Where a fix goes" in `shared/conventions.md`).

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` and `shared/templates.md`.

## 1. Scope

- A branch: the change is its diff against `main`. Find its entry by `branch` in `features.json` or `bugs.json`, or by the id in a `proto/<id>`, `feat/<id>` or `fix/<id>` name.
- A feature id: its `branch` if it has one; otherwise the code that implements its behavior on `main` (for untested `merged` features).
- A bug id: reproduce it first by following `repro`, then write a test that fails because of the bug before changing any code.
- No argument: the current branch if it isn't `main`; otherwise the first `prototyped` item in work order. If there's none, ask.

Work on `feat/<id>` (or `fix/<id>` for bugs), created from the entry's `branch` if it has one, otherwise from `main`. Never open a PR from a `proto/` branch.

## 2. Inventory

1. State the behavior, its invariants (what must always be true), and how it can fail: bad input, dependency errors, timeouts, concurrency, empty and huge data.
2. Find the tests that cover it now. Run them. For each, check that it would fail if the behavior broke: break the code in a scratch change and confirm a test fails, then undo it.
3. List the `PROTO:` shortcuts, and any `any`, unchecked casts, unvalidated input, swallowed errors or duplicated logic in the diff.

Show the user the inventory in a few lines before changing anything.

## 3. Strengthen, in order

1. **Code.** Replace shortcuts with types and structure that make the failures impossible: parse input at the boundary into validated types, make invalid states unrepresentable, give the part one owner and a narrow interface, handle each error explicitly. Remove every `PROTO:` comment by fixing what it marks.
2. **Static checks.**
   - Tests at the level that proves the behavior (often end to end for user-facing behavior), each failing without the change. Property-based tests for invariants (fast-check, Hypothesis, SwiftCheck).
   - A lint rule or type-level check for any mistake pattern found, so it can't come back anywhere.
   - Formal verification (TLA+, or a model checker) only for concurrency or state protocols where a bug would be costly, and only after the user agrees.
   - Note the command that runs these tests; step 5 records it.
3. **Prose.** Only what code and checks can't hold: a comment saying why, or one line in `AGENTS.md`. Say why layers 1 and 2 couldn't hold it.

Never weaken an existing test.

## 4. Check

`scripts/check`, the `verify` command, and `scripts/check-trace`. All must pass.

## 5. Review and PR

1. Commit `feat(<id>): <behavior>` or `fix(<id>): <title>`, push, and open a PR with the template, filling in "Where fixes landed".
2. Start a `reviewer` agent on the PR with the entry. Never review your own change. Fix what it proves, push, and review again until it's clean. If you and the reviewer disagree twice on the same point, ask the user.
3. On `main`, set the entry's `status: in_review`, `branch`, `pr`, and the test command (`verify` for features, `regression_test` for bugs), then commit and push `chore: status <id>`.

## 6. Merge

When CI passes and the review is clean: if the entry is `risky` or the diff touches auth, payments, migrations, data deletion or secrets, ask the user. Otherwise merge (`gh pr merge --squash --delete-branch`, and delete the `proto/` branch it came from), then set `status: merged` (or `fixed`) on `main` and push.

## Finish

Report: what was weak, what landed in each layer, the tests added, the PR link, and whether it merged.
