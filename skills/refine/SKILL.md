---
name: refine
description: >
  Make a task deeper, not bigger. Use for /estack:refine
disable-model-invocation: true
metadata:
  version: "1.0.0"
---

# eStack refine

I want a deeper version of this task, not a bigger one. Before rewriting the task, do these four things.

1. Say what a top professional in this field would do that I'm not asking for.
2. State the rawest materials they would start from instead of the user's summary.
3. Name the specific tools and methods they would use, and why.
4. Checks that show the result is right regardless of their or your
   opinion, each with a pass bar.

Have the rewritten prompt ask the agent to prototype any choice an experiment can settle and recommend an option based on what it observed. Leave product or preference choices that no experiment can settle for me to make.

The output is the rewritten task, written as one or more `features.json` entries that follow the full schema in `shared/conventions.md` (the plugin's `shared/` folder, two levels up from this skill's directory): a new `id`, one observable `behavior` per entry with the pass bars as its measure, `depends_on`, `risky`, `status: not_started`, and `null` for `branch`, `verify` and `pr`. Add the entries on `main` and commit and push `chore: status <ids>` only after I approve.
