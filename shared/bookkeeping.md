# Bookkeeping

What the main session records during a grind run. Only the main session edits these files, through status PRs (see "Who writes shared files" in `shared/conventions.md`).

## Hotspots

Hotspots are the files that cause merge conflicts. Work them out at the start of each run, don't keep them by hand: every file named in a `conflict` event in the timeline, plus files changed by more than a third of the last 20 merged PRs (`git log --first-parent -20 --name-only main`). Write the list to `PROGRESS.md` under "Hotspots" so the user can see it. Two items share a hotspot if their entries or `reference` code point at the same one, or their open branches both change it (`git diff --name-only origin/main...<branch>`). When a merge conflicts, log a `conflict` event with its files. If the same few files keep appearing, look at why, not at their size: usually each holds a list every feature appends to (channel names, registrations, startup wiring, an expected list in a test). Propose a `kind: refactor` entry that gives each feature its own module and builds the list from them (see "Each feature owns its entry" in `skills/refactoring`), with the finish line "adding a feature edits no shared file". Once approved, it goes ahead of new features that touch the same hotspot (see "Work order" in `shared/conventions.md`). The lasting fix is in the code; serializing builders only works around it.

## Bugs from reports

After each builder or reviewer report:
- **Flakes:** add every flake hit to that test's bug (`flake.hits`, and `runs` and `fails` when known), creating a `high` bug if none exists. A count like "3 failures in 7 runs" replaces guesses like "under heavy load".
- **Unproven concerns:** file each as a `low` bug with `confirmed: false` and the reviewer's "what would prove it" as `prove_by`. First look for an existing bug that covers it and add to that instead. A builder that proves one sets `confirmed: true` and the severity it deserves through its report.

## Repeated findings become checks

When reviewers report the same kind of problem on two PRs (an API call with no size limit, a missing cancel test, a secret that can leak), file a bug (`found_by: review`, severity `high`) to stop it in code or a check: a wrapper whose type requires the limit, a lint rule, a shared test helper, a CI scan. Until that lands, add one line for it to `AGENTS.md` under "Rules code can't enforce", marked temporary with the bug id, and delete the line when the bug is fixed.

## Timeline

Append one JSON line per event to `.estack/timeline.jsonl`, committed with the status commits on the run's status branch: `{"t": "<ISO time>", "id": "<id>", "event": "...", ...}`. Events: `builder_started` (with `kind`: session or subagent), `first_green` (from the builder's report), `pr_opened`, `review_started`, `review_done` (with `verdict` and the head commit), `ci_done` (with `result`), `conflict` (with `files`), `merged`, `blocked`. The report turns these into time per stage.
