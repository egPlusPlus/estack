---
name: plan
description: >
  This skill should be used when the user runs /estack:plan, optionally with a path, or says
  "turn this architecture into features", "plan the work from this doc", or "build the
  feature list from the prototype". Reads architecture and prototype material and writes an
  ordered, dependency-linked features.json for approval, then offers /estack:grind.
metadata:
  version: "1.1.0"
---

# eStack plan

Turn architecture and prototype material into an ordered feature list that grind can work through. This is the one stop before agents start building, so the user approves the list.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` (the `features.json` schema and "One PR per entry").

## 1. Find the inputs

A path given as an argument wins. Otherwise look at the top level and under `docs/`, matching names case-insensitively:
- **Architecture**: a folder named `architecture` or `arch`, or an `ARCHITECTURE.md` file.
- **Prototype**: a folder named `prototype`, `prototypes` or `proto`.

If there's nothing, ask the user for a path.

## 2. Read

Read all of the inputs before writing anything:
- From the architecture: the parts, the stack, what runs on a server versus locally, data stores, outside services, and anything marked risky.
- From the prototype: what it actually does (run it if its README or package scripts say how), which behaviors it demonstrates, and its shortcuts (hard-coded values, missing error handling, no validation, no tests).
- Where they disagree, the architecture says what to build and the prototype shows what was tried. List the disagreements for the user instead of picking one silently.

## 3. Write the entries

Following the schema in `shared/conventions.md`:
- One entry per observable behavior, each provable by one verify command. Split anything that needs two. Don't split for size.
- Order so each part is reachable early: the thinnest path through every part first, then features in the order the architecture depends on them, with `depends_on` set.
- Where the architecture changes the shape of code that already exists, write `kind: refactor` entries the way `/estack:refine` does (one level up from this skill's directory: `skills/refine/SKILL.md`, "Write the entries").
- Behaviors the prototype already demonstrates get a `reference` field with the prototype path that shows them. They're still `not_started`: the prototype is reference code, not merged work.
- Mark `risky` from the architecture, `AGENTS.md` and anything the user named as risky.
- Set `effort` where it differs from the default (see "Models" in `shared/conventions.md`).
- Anything the architecture plans but leaves undecided becomes a `blocked` entry with the open question as `blocked_reason`.
- If `features.json` already has entries, append with new ids. Never renumber or rewrite existing entries. If a planned behavior matches an existing entry, point to that entry instead of adding a duplicate.

If there's a prototype and `AGENTS.md` doesn't say so yet, add a line: the prototype is reference only; port its behavior with the project's types and tests, never copy its shortcuts.

## 4. Approve

Show the list as a short table (id, behavior, depends on, risky, effort, reference) and the disagreements found in step 2. Revise until the user approves it.

## 5. Commit

Record them in a status PR (see "Who writes shared files" in `shared/conventions.md`).

## 6. Hand off

When greenfield started this, and there's a GitHub repo and `scripts/check` passes, invoke `/estack:grind` with no arguments so it works through the approved list in order. If there's no repo, say that `/estack:grind` needs one and offer to create it.

When the user started this, say how many entries were added and offer `/estack:grind`.
