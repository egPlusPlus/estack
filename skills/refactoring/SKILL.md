---
name: refactoring
description: >
  How eStack builders refactor: change the structure of code without changing what it does,
  and reach a finish line a command can measure. Read by builders for every features.json
  entry with "kind": "refactor"; type /estack:refactoring to load the rules by hand.
disable-model-invocation: true
metadata:
  version: "2.0.0"
---

# eStack refactoring

A refactor changes how code is built, not what it does. It ends at a finish line a command can measure, with a check that keeps the old shape from coming back. It follows "Where a fix goes" in `shared/conventions.md` (the plugin's `shared/` folder, two levels up from this skill's directory): the lasting fix is in the code and its checks, never in a note asking people to remember. For TypeScript, `skills/typescript` (one level up) describes the shape to aim for. Each rule has an example in `references/patterns.md`.

## Before changing code

| Rule | In short |
|---|---|
| A finish line a command can measure | The goal is a number reaching a target or a check passing: "0 imports of `legacyStore` outside `src/store/`", "0 `as` casts in `src/api/`", "one module owns pricing". "Cleaner" or "simpler" is not a finish line. The entry's `verify` command measures it, and it must fail before the refactor and pass after. |
| Pin the behavior first | The existing tests must pass before and after, unchanged. Where coverage is thin, first add tests against the code as it is now (they pass today and must still pass at the end), then start. For styles and layout, unit tests can't see a regression. When the entry requires that nothing look different, pin screenshots of the affected screens in their main states first (Playwright `toHaveScreenshot`) and keep them identical; the check must fit the test budget, so pin the screens that changed, not every screen and state. When the entry doesn't require it, compare before and after by eye and say so in the PR. |
| Design for the end, deliver in steps | Ask what you'd build if this requirement had been there from the start. Aim for that shape, not a patch on the old one, then get there in steps. |

## While changing code

| Rule | In short |
|---|---|
| Subtract first | Delete dead code, unused options and parameters, and checks that can never fail before moving anything. Less code means less to move. |
| A tool, not your hands | For anything beyond a few obvious edits, write a codemod or script (for TypeScript, `ts-morph` or the compiler API). Do the first case by hand, run the tool on that case to prove it gives the same result, then run it everywhere. It must be safe to run twice. Commit it under `scripts/codemods/` when the refactor spans more than one PR. |
| Every step ends green | Each step starts from passing checks, makes one change, and runs `scripts/check --changed` before the next. If a planned step must leave the build broken for a while, say which commits in the PR description; the PR as a whole is always green. |
| Structure or behavior, never both | A refactor commit changes no behavior. If you find a behavior that needs to change, it's a separate entry: report it, don't fold it in. |
| Move the callers, then delete the old code | Move every caller to the new code and delete the old version in the same PR. No compatibility wrappers, re-exports or deprecated aliases left behind. The exception is code used outside this repo: then the entry is `risky` and the user decides. |
| Fewer layers, less state | Inline wrappers with one caller, adapters with one implementation, and functions that only pass arguments through. Prefer returning a value to changing one, a local to a field, and deriving a value to keeping two copies in sync. A reader should find where a value comes from, and what can change it, without tracing more than a couple of files. |
| Split big files by responsibility | Size costs readability; it rarely causes merge conflicts (see the next rule). A file is worth splitting when a reader can't find their way around it, or when unrelated changes keep landing in it, not when it passes a line count. Split it along the reasons it changes (pricing, tax, persistence), so each new file has one job. Move code without editing it, with a tool that rewrites the imports, and keep the move in its own commits, separate from any cleanup. A folder's `index.ts` may be its public entry point, exporting only what code outside the folder uses; the old file doesn't survive as a re-export. The finish line combines a size cap (`max-lines`), no import cycles, the same public exports, and the existing tests passing unchanged. |
| Each feature owns its entry, not a line in a shared list | Only when the entry asks for it. Shared lists conflict when several builders append to them at once; running one builder at a time removes the conflicts for free, and this pattern costs a generator or discovery step the project then maintains. Where the user has chosen it: merge conflicts come from files every feature appends to: a list of channel names, a registration file, startup wiring, the expected list in a test. Give each feature its own module that declares its part (its channels, handlers, routes, styles), and build the shared list from those modules in one place, generated or discovered, never hand-appended. Tests derive their expected lists from the same modules. The finish line is that adding a feature edits no shared file: count the feature-specific names left in the shared files, and the target is 0. |
| Data instead of branches | When each new case adds another `if`, or a second flag must stay in step with the first, replace them with a union, a map or a state machine. Leave small, local code alone when its shape is already clear. |
| One decision, one place | When the same choice is made in several places, put it behind one function or value and pass the result. The smallest diff that reaches the finish line beats a larger, more elegant one. |

## Finishing

| Rule | In short |
|---|---|
| Lock it in | End with a check that rejects the old shape, as small as will hold it: a type first, then a setting or existing rule in the project's linter, then an import-boundary rule. A custom rule with its own fixtures and tests has to pass "What a new check costs" in `shared/conventions.md`; if it doesn't, the entry's `verify` count is the lock. The entry's `verify` command runs it, and CI runs it from then on. |
| Tests assert behavior | Delete or rewrite tests that only checked the old structure (which private function was called, an internal call order), and list each one in the PR with the reason. Never loosen a test that checks behavior. |
| No drive-bys | Fix only what the entry names. Report anything else you notice so the main session can file it as a new entry or bug. |
