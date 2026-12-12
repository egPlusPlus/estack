---
name: harden
description: >
  This skill should be used when the user runs /estack:harden with an optional branch,
  feature id, bug id or area of the code, or says "harden this", "make this production ready", "add tests for
  this feature", or "fix bug-007 properly". Finds what the change does and which tests exist,
  then strengthens it in order: code (types, invariants, boundaries), then static checks
  (tests, lint rules, verification), then minimal prose. Ends with an independently
  reviewed PR, two review rounds at most.
metadata:
  version: "3.0.0"
---

# eStack harden

Make one feature or bug fix solid enough to merge. Fix problems at the highest layer that can hold them (see "Where a fix goes" in `shared/conventions.md`).

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`, `shared/principles.md` and `shared/templates.md`.

## 1. Scope

- A branch: the change is its diff against `main`. Find its entry by `branch` in `features.json` or `bugs.json`, or by the id in a `proto/<id>`, `feat/<id>` or `fix/<id>` name.
- A feature id: its `branch` if it has one; otherwise the code that implements its behavior on `main`.
- An area or path with no entry ("key storage", `src/main/key/`): the code there on `main`. This is the usual way to harden the risky parts of an app after `/estack:build`. State the behaviors it must keep in the inventory; it needs no `features.json` entry, and its branch is `feat/harden-<area>`.
- A bug id: reproduce it first by following `repro`, then write a test that fails because of the bug before changing any code.
- A `"kind": "refactor"` entry: also follow `skills/refactoring` (one level up from this skill's directory). The inventory states the end state and confirms `verify` fails on `main`.
- No argument: the current branch if it isn't `main`; otherwise the first `prototyped` item in work order. If there's none, ask.

Work on `feat/<id>` (or `fix/<id>` for bugs), created from the entry's `branch` if it has one, otherwise from `main`. Never open a PR from a `proto/` branch.

## 2. Inventory

1. State the behavior, its invariants (what must always be true), and how it can fail: bad input, dependency errors, timeouts, concurrency, empty and huge data.
2. Find the tests that cover it now. Run them. Hold each to the two edits in "Tests prove behavior" (`shared/principles.md`): break the behavior in a scratch change and confirm a test fails; change only the internals and confirm none does. Undo both.
3. List the `PROTO:` shortcuts, and any `any`, unchecked casts, unvalidated input, swallowed errors or duplicated logic in the diff.

Show the user the inventory in a few lines before changing anything.

## 3. Strengthen and check

Follow `agents/builder.md` steps 3–8 (the plugin's `agents/` folder, two levels up from this skill's directory): fix each problem at the highest layer that holds it (code, then static checks, then prose), tests that fail without the change, a span for any new path where telemetry is on, the two check speeds, flakes reported rather than retried, and never weakening a test. Harden what the inventory found; don't add tooling the change doesn't need (see "What a new check costs" in `shared/conventions.md`). In addition, for harden:
- Remove every `PROTO:` comment by fixing what it marks, and replace the other shortcuts the inventory found.
- Property-based tests for the invariants from step 2 (fast-check, Hypothesis, SwiftCheck).
- Formal verification (TLA+, or a model checker) only for concurrency or state protocols where a bug would be costly, and only after the user agrees.
- For any prose you add, say why code and checks couldn't hold it.

Before step 4, `scripts/check`, the test command for this entry, and `scripts/check-trace` (if the repo has it) must all pass, inside the test budget. Run the behavior for real once, the way a user would.

## 4. Review and PR

1. Commit `feat(<id>): <behavior>` or `fix(<id>): <title>`, push, and open a PR with the template, filling in "Where fixes landed".
2. Start a `reviewer` agent on the PR with the entry, on the reviewer line's model and effort (see "Models" in `shared/conventions.md`). A hardened PR is always reviewed: that's what the user asked for. Never review your own change. Fix what it proves about the entry, push, and have it reviewed once more. That second review is the last: if it isn't clean, show the user what's left and ask (see "Review by risk" in `shared/conventions.md`). Its suggestions go in your report, not into the PR.

## 5. Merge

Follow "Landing a PR" in `shared/conventions.md`. One status PR at the end removes the entry (or, if the PR is left waiting for the user, records `status: in_review`, `branch` and `pr`).

## Finish

Report: what was weak, what landed in each layer, the tests added, what ran for real, the PR link, whether it merged, and any suggestions for the user.
