---
name: status
description: >
  This skill should be used when the user runs /estack:status, optionally with a repo, a
  place, a status or an id, or asks "what's left", "what remains", "how much work is left",
  "show me the features", "what bugs are open", or "what hasn't been tested on Windows".
  Answers from features.json and bugs.json, never from memory.
metadata:
  version: "1.0.0"
---

# eStack status

Answer "where do things stand" from the files. Read-only.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`.

## 1. Read

Find the home and read `features.json` and `bugs.json`. Don't answer from the conversation: if you know something the files don't say, that is a missing record; say so and offer `/estack:log`.

## 2. Filter

Take the argument as a filter: a repo, a place, a status, `bugs`, `features`, `waiting`, or an id. A place means "what has and hasn't been proven there". With no argument, show everything open.

## 3. Show

Counts first, then one table. Keep it scannable: id, one line of behavior or title, status, and what is missing.

- **Features** by status: `not_started`, `prototyped`, `tests_pass`, `proven`, `blocked`. For each one that isn't `proven`, say what stands between it and proven: no tests in a repo (`verify: null`), a place it has never run in, a pending review, a `hold`.
- **Bugs** by severity, open ones only, unconfirmed ones marked. Leave out `shelved` and `wont_fix` unless asked; give their count in one line.
- **Waiting on you**: counts by kind.

For one id, show the whole entry in plain words, including its review note and history.

Never call anything "done". Say `proven`, or say what is missing: "tests pass, never run on Windows".

## Finish

One line on the next item in work order. Change nothing.
