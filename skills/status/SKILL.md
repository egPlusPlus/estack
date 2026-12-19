---
name: status
description: >
  This skill should be used when the user runs /estack:status, optionally with an area, a
  repo, a place, a status or an id, or asks "what's left", "what remains", "how much work is
  left", "show me the features", "what features exist", "what does this product do right
  now", "show the feature map", "write the map", "what bugs are open", "what's unenforced",
  "which of it is only held by a written rule", or "what hasn't been tested on Windows". Shows the feature map
  from scripts/estack map, then the tasks and bugs, from requirements.json, tasks.json and
  bugs.json, never from memory.
metadata:
  version: "5.0.0"
---

# eStack status

Answer "where do things stand" from the files. Read-only, apart from writing the generated page when asked.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`.

## 1. Read

Find the home and read `requirements.json`, `tasks.json` and `bugs.json`. Don't answer from the conversation: if you know something the files don't say, that is a missing record; say so and offer `/estack:log`.

## 2. Filter

Take the argument as a filter: an area, a repo, a place, a status, `map`, `tasks`, `bugs`, `waiting`, `unenforced`, `stale`, or an id (a requirement, task or bug). A place means "what has and hasn't been proven there". With no argument, show the map and then the open work.

`--write`, "write the map" or "as a page": run `scripts/estack map --write` and say that `FEATURES.md` is generated and never edited by hand.

## 3. Show

**The feature map.** Run `scripts/estack map` and show its output. Never build the map by hand or from memory (see "The feature map" in `shared/conventions.md`). For each requirement not `proven` in every place, say what stands between it and proven: no named test, a place it has never run in, stale proof, a pending review on a task that serves it, a `hold` on that task.

**The work.** Counts first, then one table each. Keep it scannable: id, one line of title, status, and what is missing.
- **Tasks** by status: `todo`, `prototyped`, `blocked`, and `done` ones still waiting on a review. Say which requirements each serves.
- **Bugs** by severity, open ones only, unconfirmed ones marked, with the requirement each `breaks`. Leave out `shelved` and `wont_fix` unless asked; give their count in one line.
- **Waiting on you**: counts by kind (to try, to decide, to approve), worked out from `tasks.json`.

`unenforced` and `stale` take the `UNENFORCED` and `STALE` lines of `scripts/estack files`.

For one id, show the whole entry in plain words: for a requirement, its options, enforcement, proof per place and the tasks and bugs that name it; for a task, its review note and history.

Never call anything "done". Say `proven`, or say what is missing: "tests pass, never run on Windows".

## Finish

One line on the next item in work order. Change nothing.
