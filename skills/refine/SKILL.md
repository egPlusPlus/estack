---
name: refine
description: >
  This skill should be used when the user runs /estack:refine with a task. Makes the task
  deeper, not bigger, and turns it into features.json entries for the user to approve.
disable-model-invocation: true
metadata:
  version: "2.1.0"
---

# eStack refine

Make the user's task deeper, not bigger, then write it as `features.json` entries. Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`.

## 1. Deepen

Before writing any entry, show these four parts, each in a few lines and specific to this task:

1. **What a top professional would add**: what someone excellent in this field would do that the user didn't ask for.
2. **The rawest materials**: the primary sources they would start from, instead of the user's summary.
3. **Tools and methods**: the specific named tools and methods they would use, and why each one.
4. **Checks with pass bars**: checks that show the result is right regardless of anyone's opinion, each with a pass bar.

## 2. Write the entries

One or more entries following the full schema in `shared/conventions.md`: a new `id`, one observable `behavior` per entry with the pass bars as its measure, `depends_on`, `risky`, `effort` when it differs from the default (see "Models" in `shared/conventions.md`), `status: not_started`, and `null` for `branch`, `verify` and `pr`.

If the task changes how code is built rather than what it does (a cleanup, a migration, removing a pattern across the repo), write `kind: refactor` entries as `shared/conventions.md` describes:
- The `behavior` is a structural end state a command can measure, plus "the existing tests pass unchanged". Set `verify` to that command now, written out in full in every entry: never a placeholder like "same as above", because builders run it exactly as written. If the command is long, put it in a script (for example `scripts/check-no-any <folder>`) as part of the first entry and call the script.
- Split a repo-wide refactor by folder or module, so each PR is reviewable and builders working in parallel don't touch the same files. Order them with `depends_on`: shared types and settings first, leaf modules last. If the refactor removes a hotspot (files that keep causing merge conflicts), say so: it then goes ahead of new features that touch those files.
- Where the code being changed has few tests, add a plain entry first that pins its current behavior with tests (for styles and layout, screenshots of every affected screen, since unit tests don't see a broken layout), and make the refactor entries depend on it.
- If the change touches more than a few files, say that the first entry should build the codemod (see `skills/refactoring`, one level up from this skill's directory).

Sort the open choices:
- A choice an experiment can settle stays in the entry, to be decided by prototype (see `shared/decisions.md`).
- Product or preference choices that no experiment can settle are listed for the user to answer now.

## 3. Approve and record

Show the entries and the open product choices. Revise until the user approves. Then add the entries in a status PR (see "Who writes shared files" in `shared/conventions.md`).
