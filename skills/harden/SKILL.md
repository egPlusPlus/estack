---
name: harden
description: >
  This skill should be used when the user runs /estack:harden with an optional branch,
  feature id or bug id, or says "harden this", "make this production ready", "add tests for
  this feature", "turn the experiment into a real feature", or "fix bug-007 properly". Finds
  what the change does and which tests exist, then strengthens it in order: code (types,
  invariants, boundaries), then static checks (tests, lint rules), then minimal prose. Ends
  with a review by a different agent before anything lands.
metadata:
  version: "4.0.0"
---

# eStack harden

Make one feature or bug fix solid enough to land. Fix problems at the highest layer that can hold them (see "Where a fix goes" in `shared/conventions.md`).

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`, `shared/principles.md` and `shared/templates.md`.

## 1. Scope

- A feature id: its `branches` if it has any; otherwise the code that implements its behavior on main (for untested landed features).
- A branch: find its entry by `branches`, or by the id in a `proto/<id>`, `feat/<id>` or `fix/<id>` name.
- A bug id: reproduce it first by following `repro`, then write a test that fails because of the bug before changing any code. If no test can reach it (a feel, a real device), say so and plan a `review` instead of pretending.
- No argument: the current branch if it isn't main; otherwise the first item in work order. If there's none, ask.

Stop before starting if the entry has a `hold`, or its prototype's review is `pending` or `failed`: hardening something the user hasn't accepted wastes the work. Say which, and offer `/estack:review`.

Work on `feat/<id>` (or `fix/<id>`) in each repo the entry touches, created from the entry's branch there if it has one, otherwise from main. Never land a `proto/` branch.

## 2. Inventory

1. State the behavior, its invariants (what must always be true), and how it can fail: bad input, a peer that misbehaves or disappears, timeouts, concurrency, empty and huge data.
2. Find the tests that cover it now, in every repo. Run them. Hold each to the two edits in "Tests prove behavior" (`shared/principles.md`): break the behavior in a scratch change and confirm a test fails; change only the internals and confirm none does. Undo both.
3. List the `PROTO:` shortcuts, and any unchecked casts, unvalidated input, swallowed errors or duplicated logic in the diff.
4. Split what a check can prove from what only a place can show. Try hard to move things into the first group: a pure function pulled out of a view, a recorded input replayed in a test, a measurement with a pass bar.

Show the user the inventory in a few lines before changing anything.

## 3. Strengthen and check

- Fix each problem at the highest layer that holds it: code first (validated types at boundaries, invariants, invalid states unrepresentable, narrow interfaces), then static checks (tests that fail without the change, property tests for the invariants, a lint rule for any mistake pattern), then prose only for what neither can hold, saying why.
- Remove every `PROTO:` comment by fixing what it marks.
- Tests use specific assertions. Confirm each new test fails without the change.
- Across repos, work in dependency order, and keep each repo building against the others' branches at every step.
- While working, run `scripts/check --changed` (or the changed tests directly) and the verify command. A test that passes and fails on the same code is a flake: file it, don't rerun it into passing.
- Never weaken, skip or delete a test. If one looks wrong, stop and ask.
- Formal verification (TLA+, a model checker) only for concurrency or state protocols where a bug would be costly, and only after the user agrees.

Before step 4, the full `scripts/check` and the entry's verify commands must pass in every repo it touches. Say what couldn't run and why.

## 4. Review

1. Commit `feat(<id>): <behavior>` or `fix(<id>): <title>` in each repo and push the branches. Where a repo lands by pull request, open one with the change description from the template.
2. Start a `reviewer` agent with the entry and, per repo, the path, branch and base, on the reviewer line's model and effort (see "Models" in `shared/conventions.md`). Never review your own change. Fix what it proves, push, and review again until it's clean. If you and the reviewer disagree twice on the same point, ask the user. File its unproven concerns as low, unconfirmed bugs.

## 5. Land and record

Follow "Landing work" in `shared/conventions.md`. Then:
- `status: tests_pass`, `verify` per repo, `proven.tests` with today's date.
- If `prove_on` is only `tests`, `status: proven`.
- For each other place: if agents can reach it, run it there and record it. If only the user can, write a fresh `review` (`kind: try`, `state: pending`); a `passed` review of the prototype doesn't carry over if hardening changed what they would see, so move it to `history`. If the place isn't available at all (no such machine), leave `proven` empty for it and say so: the entry stays `tests_pass`.
- `PROGRESS.md`.

## Finish

Report: what was weak, what landed in each layer, the tests added, where it landed, what the checks couldn't prove and where it has still never run, and what is waiting on the user to try.
