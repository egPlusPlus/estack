---
name: prototype
description: >
  This skill should be used when the user runs /estack:prototype with a feature id or
  description, or says "prototype this", "spike this", "just make it work", or "quick and
  dirty version". Builds the feature fast on a proto/<id> branch with no tests, to see it
  working before hardening.
metadata:
  version: "1.2.0"
---

# eStack prototype

Make the feature work, fast, so the user can see it. No tests. `/estack:harden` makes it solid later.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`.

## 1. Pick

- A feature id: use that entry.
- A description: write it as one observable behavior, add it to `features.json` as `not_started` with every field from the schema (in a status PR, see "Who writes shared files" in `shared/conventions.md`), and use it.
- Nothing: the next `not_started` feature in work order.

## 2. Build

1. Branch `proto/<id>` from up-to-date `main`.
2. Make the behavior work end to end, by the shortest honest path. No tests, no refactors outside the feature, no polish.
3. Still follow the existing types and boundaries; don't add `any`, disabled lint rules or hard-coded secrets to go faster. Note each shortcut you take as a `// PROTO:` comment so harden can find them.
4. If telemetry is on (the repo has `scripts/check-trace`), add a span for the feature's main action, so it shows up in `/estack:observe`.

For a `kind: refactor` entry, the prototype is the tool, not the whole change: write the codemod or script (see `skills/refactoring`, one level up from this skill's directory), run it on one module, and show the diff and that module's tests passing. Skip the span; a refactor adds no new action.

## 3. Show it working

Run `scripts/start` (or `scripts/restart`), then do the behavior for real: call the endpoint, click through the UI (screenshot it), or run the action. Show the user what happened. If it doesn't work yet, keep going; if it's still stuck after about five attempts, stop and say what's blocking it.

## 4. Record

Commit on the branch (`proto(<id>): <behavior>`) and push it. Set the entry's `status: prototyped` and `branch: proto/<id>` in a status PR. Never merge or open a PR from a prototype branch; harden builds `feat/<id>` from it.

## Finish

Tell the user: what works, what it looked like, the shortcuts taken (the `PROTO:` list), and next: `/estack:harden proto/<id>` when they're happy with it.
