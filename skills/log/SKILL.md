---
name: log
description: >
  This skill should be used when the user runs /estack:log with a description, or says "log
  this bug", "add this as a feature", "add a requirement", "track this", "note that for
  later", "shelve that", "retire that", or describes something broken or wanted that should
  be recorded rather than done now. Adds or updates one requirement in requirements.json, one
  task in tasks.json, or one bug in bugs.json, in the right shape.
metadata:
  version: "5.0.0"
---

# eStack log

Turn something the user said into well-formed entries, so it is never only in a conversation. Record; don't start the work.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`.

## 1. Decide what it is

- Something the product should do or promise: a **requirement**.
- Work to do: a **task** (`build`, `fix`, `chore`, `decide`). A wanted feature is usually both: a requirement, and a `build` task that serves it.
- Something that exists and does the wrong thing: a **bug**.
- A change to an existing entry (shelve it, hold it, mark it risky, retire a requirement, a new answer, a correction): **update** that entry.

Look for an existing entry that already covers it before adding one. If one does, update it and say which. A new variant of something already there is an added option on that requirement, not a new requirement.

## 2. Write it

**Requirement.** One observable `statement` someone could check, never a piece of work: "the pointer stays inside the session view", not "add pointer lock". One per thing a person would notice missing (see "requirements.json" in `shared/conventions.md`): two such things are two entries; variants are `options`. Fill `area`, `name`, `kind`, `repos` and `prove_on` (`["tests"]` unless part of it can only be shown in a place). `status` is `not_built` in every place, `proof` is `null` for every place in `prove_on` (an object with one key per place, e.g. `{"tests": null}`, the same shape as `status`), `enforced_by` empty. A nonfunctional one also takes `applies_to`, and `metric` and `target` when it is a number; `baseline` is left out until someone measures it.

**Task.** `title`, `type`, the `requirements` it serves (a `build` serves at least one), `repos`, `depends_on`, `risky`, `status: todo`, `bug: null` (the bug id for a `fix`), `branches: {}`, `hold: null`, `review: null`. The id is `task-<next>`; raise `next` in the same write. If part of it can only be judged by a person, add `"review": {"kind": "try", "state": "wanted", "good": "<what they should see>"}`; first ask whether a test or a measurement could decide it instead. A `decide` takes the question as `blocked_reason` and the choices as `options`.

**Bug.** `breaks`: the requirement it breaks. If none covers what broke, add that requirement with `inferred: true` and ask the user to confirm it. `expected`, `saw` and `repro` in the user's words where they gave them; don't tidy `saw` into a diagnosis. `place` where it was seen, `repos` if known, `severity`, `found_by`. If nobody has reproduced it, `confirmed: false` with `prove_by`, a concrete step someone can run. No `fix` task yet; `/estack:harden` adds it.

**Update.** Change only what the user asked. `hold` (on a task), `shelved`, `wont_fix` and `retired` take the user's own words as the reason. Never clear a `hold`, un-shelve something or bring back a retired requirement unless the user says so now.

A new requirement id is the area prefix and the next unused number; a new bug id the next unused `bug-` number. Never renumber or reuse one.

## 3. Ask only what's missing

If the statement can't be written as something checkable, or a bug has no `expected`, ask one short question. Don't ask for what you can find in the repos.

## 4. Record

Write the entries and run `scripts/estack files`; fix anything it reports. Update the counts in `PROGRESS.md` if they changed, and commit if the home is a git repo (`chore: status <ids>`).

## Finish

Show each entry in two or three plain lines and where the work falls in the work order. Don't start on it unless the user asks.
