---
name: plan
description: >
  This skill should be used when the user runs /estack:plan, optionally with a path, or says
  "turn this architecture into features", "plan the work from this doc", "what's left to
  build", or "build the feature list from the prototype". Compares architecture and prototype
  material with what's built and writes a short, ordered features.json of what's missing for
  approval, then offers /estack:grind.
metadata:
  version: "2.0.0"
---

# eStack plan

Turn the gap between the design and the running app into a short list that grind can work through. The list holds what's open, never everything the app does. The user approves it.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` (the `features.json` schema and "One PR per entry").

## 1. Find the inputs

A path given as an argument wins. Otherwise look at the top level and under `docs/`, matching names case-insensitively:
- **Architecture**: a folder named `architecture` or `arch`, or an `ARCHITECTURE.md` file.
- **Prototype**: a folder named `prototype`, `prototypes` or `proto`.

If there's nothing, ask the user for a path.

## 2. Is there an app yet?

- **No app code beyond the setup.** Don't write a list of the whole app. Say that `/estack:build` builds it from these inputs in one pass and that the list comes afterward, and offer to run it. Write an entry-by-entry list for an unbuilt app only if the user asks for that after hearing this.
- **An app exists.** Continue.

## 3. Read and compare

Read all of the inputs, then the app:
- From the architecture: the parts, the stack, data stores, outside services, and anything marked risky.
- From the prototype: every screen, state and behavior it shows.
- From the app: run it (`scripts/start`) and walk the same screens. Note what's missing, what's broken, what differs from the design, and which paths only run against mocks.
- Where the architecture and the prototype disagree, list the disagreement for the user instead of picking one silently.

## 4. Write the entries

Following the schema in `shared/conventions.md`:
- One entry per observable behavior that's missing or wrong, each provable by one verify command. Split anything that needs two. Don't split for size.
- **Every entry is something a user would notice.** An entry that isn't (a refactor, a tool, a check) must name the user-visible entry it unblocks in `unblocks`, and say why that entry can't be done without it. If it can't, leave it out.
- **No entry contradicts itself.** Read each one for two requirements that can't both hold (for example "leaves the shared list unchanged" and "adds its own item").
- **No verify command pins an exhaustive shared list** (every channel, every route, every selector). Each new feature would have to edit it, and the list becomes the next conflict. Verify the entry's own behavior.
- **A verify command fits the test budget** (see "Test budget" in `shared/conventions.md`). If proving the behavior needs something slow, say so and ask.
- Order by what the user wants first, with `depends_on` set.
- Behaviors the prototype demonstrates get a `reference` field with the prototype path that shows them.
- Mark `risky` from the architecture, `AGENTS.md` and anything the user named as risky.
- Set `effort` where it differs from the default (see "Models" in `shared/conventions.md`).
- If `features.json` already has entries, append with new ids. Never renumber or rewrite existing entries. If a planned behavior matches an existing entry, point to that entry instead of adding a duplicate.

**Product choices come out now.** List every choice an entry depends on that no experiment can settle (limits, wording, what happens in an edge state, look and feel). Get an answer for each before approval. Only a choice the user defers by name becomes a `blocked` entry with the question as `blocked_reason`.

## 5. Approve

Show the list as a short table (id, behavior, depends on, risky, effort, reference), the disagreements from step 3, and the product choices with their answers. Revise until the user approves it.

## 6. Commit

Record them in a status PR (see "Who writes shared files" in `shared/conventions.md`).

## 7. Hand off

Say how many entries were added, and offer `/estack:grind` for the list and `/estack:harden <area>` for the risky parts. Never start grind without the user asking.
