---
name: log
description: >
  This skill should be used when the user runs /estack:log with a description, or says "log
  this bug", "add this as a feature", "track this", "note that for later", "shelve that", or
  describes something broken or wanted that should be recorded rather than done now. Adds or
  updates one entry in features.json or bugs.json in the right shape.
metadata:
  version: "1.0.0"
---

# eStack log

Turn something the user said into a well-formed entry, so it is never only in a conversation. Record; don't start the work.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`.

## 1. Decide what it is

- Something that should happen and doesn't exist: a **feature**.
- Something that exists and does the wrong thing: a **bug**.
- A change to an existing entry (shelve it, hold it, mark it risky, a new answer, a correction): **update** that entry.

Look for an existing entry that already covers it before adding one. If one does, update it and say which.

## 2. Write it

**Feature.** One observable `behavior` someone could check, never a task: "the pointer stays inside the session view", not "add pointer lock". If the description holds two behaviors, write two entries. Fill `repos` (every repo that needs a change), `depends_on`, `risky`, and `prove_on`: `["tests"]` unless part of it can only be shown in a place. If part of it can only be judged by a person, add `"review": {"kind": "try", "state": "wanted", "good": "<what they should see>"}`; first ask whether a test or a measurement could decide it instead. `status: not_started`.

**Bug.** `expected`, `saw` and `repro` in the user's words where they gave them; don't tidy `saw` into a diagnosis. `place` where it was seen, `repos` if known, `severity`, `found_by`. If nobody has reproduced it, `confirmed: false` with `prove_by`, a concrete step someone can run.

**Update.** Change only what the user asked. `hold`, `shelved` and `wont_fix` take the user's own words as the reason. Never clear a `hold` or un-shelve something unless the user says so now.

A new `id` is the area prefix and the next unused number. Never renumber or reuse one.

## 3. Ask only what's missing

If the behavior can't be written as something checkable, or a bug has no `expected`, ask one short question. Don't ask for what you can find in the repos.

## 4. Record

Write the entry, update the counts in `PROGRESS.md` if they changed, and commit if the home is a git repo (`chore: status <id>`).

## Finish

Show the entry in two or three plain lines and where it falls in the work order. Don't start on it unless the user asks.
