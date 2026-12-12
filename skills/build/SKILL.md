---
name: build
description: >
  This skill should be used when the user runs /estack:build, optionally with a page or
  feature, or says "build the app from the prototype", "build the whole thing in one pass",
  "build this page", or "add this feature". Builds the whole app from the architecture and
  prototype in one pass, or one whole page or feature in an existing app, with tests, then
  runs it and lists what's broken or missing.
metadata:
  version: "1.0.0"
---

# eStack build

Build in one pass, with the whole design in view. One session that sees every screen and the full architecture produces a consistent structure; building one behavior at a time from a list loses that, and pays for a worktree, a review and a status change per behavior. The work list comes afterward, from what running the app shows.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` and `shared/principles.md`.

Two modes:
- **Whole app**: no argument, and the repo has no app code beyond the setup.
- **One page or feature**: an argument, or the repo already has an app.

## 1. Check the inputs

Find the architecture and the prototype the way `/estack:plan` does (a path given as an argument wins).

**Whole app.** Read all of both before writing any code. Then ask, in one round, only what they don't answer:
- Which technical assumptions are risky (an outside API's request shape, a native module, a model or binary the app drives), and has each been tried with throwaway code? Offer to spike the untried ones now, about 15 minutes each, outside the repo.
- Product choices the prototype implies but doesn't settle (limits, empty and error states, what happens on overflow). List them and get answers.
- Anything in the architecture no screen uses (a table, a service, an agent). Ask whether to leave it out; the default is to leave it out.

Don't start until the open product choices are answered or the user defers them by name.

**One page or feature.** Ask the user to update the prototype for it first, or do it with them: it's the cheapest place to settle states and wording. Note any schema, IPC or API changes it needs. If it touches a risky area (see `risky` in `shared/conventions.md`), say so now: it ends with `/estack:harden`, not a plain merge.

## 2. Build

On one branch (`build/app` for the whole app, `feat/<short-name>` for a page or feature):

1. Follow the architecture for structure and the prototype for what each screen shows and does. Where they disagree, ask.
2. Read `AGENTS.md`, and the builder skill files it lists, and follow them for the files they apply to.
3. Build every screen and flow, not a slice. Use mock data and a mock key where a real service isn't available, behind the same interface the real one uses, and say which paths are mocked.
4. Keep the layers from "Where a fix goes" in `shared/conventions.md`: outside data parsed at the edges, decisions in plain functions, thin handlers and components.
5. Write tests as you go for the logic and the boundaries (see "Tests prove behavior" in `shared/principles.md`). The whole suite must fit the test budget in `AGENTS.md` (see "Test budget" in `shared/conventions.md`); give the test runner a hard time limit.
6. Refactor a file when a reader can't find their way around it. Don't add tooling, generators or custom lint rules to do it.
7. Build nothing the design doesn't show: no speculative tables, options or abstractions.

`scripts/check` must pass before step 3.

## 3. Run it for real

1. `scripts/start`, then walk every screen and the main flows the way a user would (use the browser or app tools if available, and screenshot each screen).
2. Say plainly what was exercised for real and what was only exercised through mocks or tests. Never report a path as working that hasn't run.
3. Ask the user to do the same with real content and a real key, and collect what they find.

## 4. Land

1. Add or update the README's feature section: one line per capability, grouped by area (see "Where the record lives" in `shared/conventions.md`).
2. Commit, push and open one PR. Merge when CI passes, unless the change touches a risky area: then run `/estack:harden` on the branch first.
3. If there's no e2e smoke test in CI yet, add one that launches the app and does one real action, and confirm it passes several times in a row.

## 5. List what's left

Compare the running app with the design and with what step 3 found. Propose a short list for the user to approve:
- Missing or broken behavior, as `features.json` or `bugs.json` entries.
- The risky areas that deserve `/estack:harden` (secrets, trust boundaries, migrations, the real path to an outside service).
- Mocked paths that still need a real run.

Record the approved entries in a status PR. The list holds what's open, never what was built.

## Finish

Tell the user: what was built, what ran for real and what didn't, the list from step 5, and next: `/estack:harden <area>` for the risky parts, or `/estack:grind` for the list.
