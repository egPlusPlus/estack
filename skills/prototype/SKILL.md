---
name: prototype
description: >
  This skill should be used when the user runs /estack:prototype with a task id, a
  requirement id or a description, or says "prototype this", "spike this", "just make it
  work", "let's experiment", "I want to see how it feels", or "quick and dirty version".
  Builds a build task fast on a proto/<task id> branch in each repo it touches, with no
  tests, to see the requirement working before hardening. Marks the task prototyped with a
  try review. Never merged.
metadata:
  version: "5.0.0"
---

# eStack prototype

Make it work, fast, so the user can see it. No tests. `/estack:harden` makes it solid later.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`.

## 1. Pick

- A task id: use that task. It must be a `build` task.
- A requirement id: add a `build` task that serves it (the next id from `next`, raising `next`), then use that.
- A description: write the requirement and a `build` task for it by `/estack:log`'s rules (one observable `statement`, options kept inside one requirement, every field from the schema), then use the task.
- Nothing: the next `todo` build task in work order (see "Work order").

## 2. Build

1. In each repo the task touches, branch `proto/<task id>` from up-to-date main, or from the branch the user names (a prototype can sit on top of another). Record every branch in the task's `branches`.
2. Make the requirement's `statement` true end to end, by the shortest honest path, with each of its `options` where it has them. No tests, no refactors outside the task, no polish.
3. Still follow the existing types and boundaries; don't weaken a check, disable a lint rule, hard-code a secret or loosen a safety rule in `AGENTS.md` to go faster. Note each shortcut you take as a `// PROTO:` comment so harden can find them.
4. Anything risky the prototype switches on (a private API, a new permission, a changed wire format) sits behind a setting that is off by default.
5. If the user said the work must not merge, set the task's `hold` in their words.

## 3. Show it working

Build it, and run it where you can reach: a command, a simulator, a browser, the machine you are on. Getting it to a place that interrupts the user (installing on a device, restarting an app they use) follows "Approval tiers" in `shared/conventions.md`: ask unless a standing approval covers it, say what it replaces, and record it under "Running and installed".

If it doesn't work yet, keep going; if it's still stuck after about five attempts, stop and say what's blocking it.

## 4. Record

Commit on the branches (`proto(<task id>): <title>`) and push them. Never merge a prototype branch or open a pull request from one; harden builds `feat/<task id>` from it.

Set the task's `status: prototyped`. A prototype nearly always exists to be judged by a person, so write its `review` now (`kind: try`, `state: pending`): the steps, what good looks like (from the requirement's `statement`), what you guessed or never ran, where it is, and how to put the normal build back. Each requirement it serves that was `not_built` becomes `prototyped` in every place in its `prove_on`; never touch a place that is already `tests_pass` or `proven`. Then update `PROGRESS.md`.

## 5. Next rounds

When the user says how it went, record their words in `answer` first, move the round to `history`, then make the change and ask again with a fresh note. "Works, but too fast" is `failed` with that answer, and the next round is the fix. A `passed` answer here writes no proof: the prototype is not what will land.

## Finish

Tell the user: what works, what to try and where, the shortcuts taken (the `PROTO:` list), what is running or installed that isn't the normal build and how to undo it, and next: `/estack:harden <task id>` when they're happy with it.
