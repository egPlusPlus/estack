---
name: fix
description: >
  This skill should be used when the user runs /estack:fix, reports a bug ("this is broken",
  "X doesn't work", "I'm seeing an error"), or asks to fix an entry in bugs.json. Records the
  bug, reproduces it with a failing test, fixes it in its own pull request, and keeps the
  test as a regression guard.
metadata:
  version: "0.4.0"
---

# eStack fix

Fix one bug test-first, in its own branch and PR.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` and `shared/observability.md`.

## 1. Record

1. If the user named a bug id, read it from `bugs.json`.
2. If the user described a new bug, write the entry with the main session on `main`: title, `expected`, `saw`, `repro`, `parts`, `found_by: you`, and a proposed `severity` (confirm severity with the user only if unclear). Commit `chore: record <id>`.
3. With no argument, take the highest-severity `open` bug.

## 2. Investigate

1. Run `./init.sh`.
2. Reproduce the bug by following `repro`. Use the trace, logs and metrics in the Grafana stack to locate where expected and actual diverge (see `shared/observability.md` for querying).
3. If it can't be reproduced, record what was tried in the bug entry and ask the user for more detail. Stop.
4. If the bug touches UI and there's no accepted "Visual style" record, the fix can still proceed; only new UI needs the style gate.

## 3. Fix

1. Branch `fix/<id>` from up-to-date `main`.
2. **Write the regression test first**, at the lowest level that reproduces the bug faithfully. It must fail on the current code for the reason in `saw`. Show the failing output.
3. Fix the root cause, not the symptom. If the same class of bug could exist elsewhere (same pattern, same helper), check those places too and include fixes or note them.
4. Verify: the regression test, the full suite, lint, types, trace check.
5. Stop rules from `shared/conventions.md` apply.
6. Commit `fix(<id>): <title>`, push, open a PR with the template, and add any lesson (lint rule, test, CLAUDE.md line) to the same PR.

## 4. Review and merge

Same as build-feature steps 5 and 6: `reviewer` subagent until clean, CI green, user approval if risky, squash merge. Then on `main` set the bug's `status: fixed`, `pr`, and `regression_test`, update `PROGRESS.md`, and commit `chore: update status after #<pr>`.

Report: what was wrong, the root cause in one line, the regression test, and the PR link.
