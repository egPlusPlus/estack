# Bookkeeping

What the main session records during a grind run. `features.json`, `bugs.json` and `PROGRESS.md` change only through the run's status PR (see "Who writes shared files" in `shared/conventions.md`); the timeline is local.

The rule behind everything here: a run reports what it noticed and the user decides what becomes work. Nothing in this file adds an entry on its own.

## Hotspots

Hotspots are the files that cause merge conflicts between parallel builders. With one builder (the default) there are none, and this section doesn't apply.

With `--parallel` above 1, work them out at the start of the run: every file named in a `conflict` event in the timeline, plus files changed by more than a third of the last 20 merged PRs (`git log --first-parent -20 --name-only main`). Two items share a hotspot if their entries or `reference` code point at the same one, or their open branches both change it (`git diff --name-only origin/main...<branch>`).

**Hotspots are a scheduling fact.** Items that share one run one after another; that's the whole fix. Don't propose restructuring the app so builders can run in parallel: a generated registry or per-feature module layout is real code the project then maintains, bought to save a few merges. If conflicts still dominate a run, say so in the report with the files and counts, and suggest lowering `--parallel`. A refactor that removes a hotspot is the user's idea or it isn't written.

## Flakes

After each builder or reviewer report, add every flake hit to that test's bug (`flake.hits`, and `runs` and `fails` when known), creating a `high` bug if none exists. A flake is a defect someone saw, so it's the one kind of entry a run files without asking. `runs` is how many times the test ran on the same commit and `fails` is how many of those failed; a count like "3 failures in 7 runs" replaces guesses like "under heavy load". A flaky test on `main` stops other merges until it's fixed (see "Work order" in `shared/conventions.md`).

## Suggestions

Everything else an agent noticed goes in the run's report under "Suggestions", for the user to accept or ignore:
- A reviewer's unproven concern, with the step that would prove it.
- A finding outside the entry (a way around a tool, a gap elsewhere in the code).
- A refactor or cleanup someone thinks would help.

A suggestion becomes an entry only when the user says so.

## Repeated findings

When reviewers report the same kind of problem on three PRs (an API call with no size limit, a missing cancel test), it's worth stopping at the source. Apply "What a new check costs" in `shared/conventions.md`:
- If a small check holds it (an existing lint rule, a type, a short test helper), propose that to the user.
- Otherwise add one line to `AGENTS.md` under "Rules code can't enforce", so builders read it before writing code. That line is the fix, not a placeholder for a tool.

## Timeline

Append one JSON line per event to `.estack/timeline.jsonl` (local and git-ignored): `{"t": "<ISO time>", "id": "<id>", "event": "...", ...}`. Events: `builder_started` (with `kind`: session or subagent), `first_green` (from the builder's report), `pr_opened`, `review_started`, `review_done` (with `verdict` and the head commit), `ci_done` (with `result`), `conflict` (with `files`), `merged`, `blocked`. The report turns these into time per stage.
