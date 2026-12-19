---
name: adopt
description: >
  This skill should be used when the user runs /estack:adopt, or says "set up estack on
  this project", "adopt these repos", "start tracking features and bugs here", or "catch up
  on this codebase". Reads an existing project (one repo or several that ship together),
  records its features, bugs, repos and places, and adds a check script to each repo, without
  changing how anything runs.
metadata:
  version: "1.0.0"
---

# eStack adopt

Bring an existing project into eStack. Reconstruct from evidence, mark guesses, confirm with the user, and add only what eStack needs.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` and `shared/templates.md`.

If the home already has `features.json`, this is a refresh: compare it with the repos, report what drifted, and update only with the user's approval.

## 1. Find the shape

- Which repos make up the project, and which builds on which. If that isn't clear from the folder, ask.
- The home (see "The home" in `shared/conventions.md`). For several repos, propose the folder that holds them; say whether it is a git repo, and offer to make it one only if the user wants history.
- The places: every device, operating system or account the project has to work on, and which of them agents can reach from this machine. Ask the user for the ones only they can reach.

## 2. Read

Use parallel read-only subagents for large repos, one per repo or area. Read:
- READMEs, docs, any `AGENTS.md` or `CLAUDE.md`.
- Build files and CI: how each repo builds, tests and runs.
- Entry points, screens, protocols and data models.
- Tests: what exists and whether it passes (run it).
- Git history, open branches, and issues and pull requests if available.
- `TODO`, `FIXME` and `HACK` comments.
- Earlier handover notes or session summaries, if the user points to any.

## 3. Record

Mark anything inferred with `"inferred": true`.
- `features.json`: one entry per existing behavior. `tests_pass` only where a test truly proves it, with that command in `verify`; a behavior with no test is `tests_pass` with `verify: null` and is listed in the gap report. `proven` only for places where there is evidence it ran (the user said so, or you ran it). Work on unmerged branches is `prototyped` with its real branch names; if the user said a branch must not merge, set `hold` in their words. Planned work is `not_started`.
- `prove_on` per entry: `["tests"]` unless the behavior can only be shown in a place.
- `bugs.json`: open bug reports, failing tests and clear defects, with `found_by: adopt` and the evidence. Things the user set aside are `shelved`.
- `AGENTS.md` from the template: repos with their real `lands` rule (how changes reach main today, not how they should), places, and models. Leave "Approvals" empty and ask the user what standing approvals they want; write them only in their words. If a `CLAUDE.md` exists, keep it and add `@AGENTS.md` as its first line.
- `PROGRESS.md` from the template, including what is running and installed where right now.
- For everything waiting on the user that you found (untried prototypes, open choices), write the `review` or `blocked_reason` so it shows up in `/estack:review`.

## 4. Add a check script to each repo

`scripts/check` from the template, wrapping the commands the repo already uses, on a branch in that repo. Run it. If it fails on main, that is a bug entry, not something to fix here.

## 5. Confirm, in one round

Show a short summary and ask: is the feature list right, which entries are risky, what must never land without a yes, and what order the not-started work goes in.

## 6. Gap report

List gaps by layer, each as a proposed `not_started` feature or a bug (don't fix anything here):
1. **Code**: unvalidated input at boundaries, invalid states that can be represented, tangled parts.
2. **Checks**: behaviors with `verify: null`, failing or flaky tests, lint and type checks that are off, no CI.
3. **Places**: behaviors that have never run in a place they must work in.
Secrets committed to a repo are urgent: tell the user to rotate them.

## Finish

Tell the user: what the project is, how many features (tests pass, proven, never run somewhere), open bugs, what is waiting on them, the top three gaps, and the next command (usually `/estack:review`, then `/estack:harden` on the riskiest untested feature).
