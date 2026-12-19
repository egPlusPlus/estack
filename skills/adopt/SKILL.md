---
name: adopt
description: >
  This skill should be used when the user runs /estack:adopt, or says "set up estack on
  this project", "adopt these repos", "start tracking features and bugs here", "catch up
  on this codebase", or "convert this home to the new format". Reads an existing project (one
  repo or several that ship together), records what it does and promises as requirements, the
  unfinished work as tasks, its bugs, repos and places, copies in scripts/estack and adds a
  check script to each repo, without changing how anything runs. Also converts an older home.
metadata:
  version: "5.0.0"
---

# eStack adopt

Bring an existing project into eStack. Reconstruct from evidence, mark guesses, confirm with the user, and add only what eStack needs.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` and `shared/templates.md`.

If the home already has `requirements.json`, this is a refresh: compare it with the repos, report what drifted, and update only with the user's approval. If it has `features.json` instead, convert it first (see "Converting an older home" below).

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
- `requirements.json`: what the product does now. One requirement per thing a person would notice missing (see "requirements.json" in `shared/conventions.md`); variants of one thing are its `options`. Latency, security and privacy promises are `nonfunctional`, with `applies_to`; where the promise is a number, add `metric`, `baseline` and `target`. The baseline comes from a measurement you actually ran; if you couldn't run one, leave it out and say so. Never guess a number.
- Status per place: `tests_pass` where it has landed. `proven` on `tests` only where a named test exists and passes now: record it in `enforced_by` and set `proof` to today's date, the current commit per repo, and `by: check`. `proven` on another place only with evidence (the user said so with a date, or you ran it there).
- `enforced_by`: honestly. A test counts only if its name is in the file and it checks this requirement. A requirement nothing holds stays empty and goes in the gap report.
- `tasks.json` (`{"next": 1, "tasks": []}`, then raise `next` with each task): unfinished and planned work. Work on unmerged branches is a `build` or `fix` task, `prototyped`, with its real branch names; if the user said a branch must not merge, set `hold` in their words. Planned work is `todo`. An open choice is a `decide` task.
- `bugs.json`: open bug reports, failing tests and clear defects, each with `breaks`, `found_by: adopt` and the evidence. Things the user set aside are `shelved`.
- `AGENTS.md` from the template: repos with their real `lands` rule (how changes reach main today, not how they should), places, and models. Leave "Approvals" empty and ask the user what standing approvals they want; write them only in their words. If a `CLAUDE.md` exists, keep it and add `@AGENTS.md` as its first line.
- `PROGRESS.md` from the template, including what is running and installed where right now.
- For everything waiting on the user that you found (untried prototypes, open choices), write the task's `review` or `blocked_reason` so it shows up in `/estack:review`.

## 4. Add the scripts

- Copy the plugin's `shared/scripts/estack` to `scripts/estack` in the home and keep it executable (see "scripts/estack" in `shared/templates.md`).
- `scripts/check` from the template in each repo, wrapping the commands the repo already uses, on a branch in that repo. Run it. If it fails on main, that is a bug entry, not something to fix here.
- The home's `scripts/check` runs `scripts/estack files` (only that, when the home is not itself a repo with checks).

## 5. Confirm, in one round

Show a short summary and ask: are the requirements and their areas right (inferred ones first), which tasks are risky, what must never land without a yes, and what order the `todo` tasks go in.

## 6. Gap report

List gaps by layer, each as a proposed task or a bug (don't fix anything here):
1. **Code**: unvalidated input at boundaries, invalid states that can be represented, tangled parts.
2. **Checks**: unenforced requirements (list every one), requirements held only by a `rule`, failing or flaky tests, lint and type checks that are off, no CI.
3. **Places**: requirements that have never run in a place they must hold in.
Secrets committed to a repo are urgent: tell the user to rotate them.

## Converting an older home

An older home has `features.json`: one entry per behavior, holding both the promise and the work. Split it, show the user the result, and only then write.

- **Requirements.** Each feature's `behavior` becomes a requirement `statement` with the same `id`, a short `name`, and an `area` from the id's prefix; ask the user to confirm the areas. Features that are variants of one thing merge into one requirement with `options`: propose the merges, and the user confirms them. `prove_on`, `repos`, `reference` and `inferred` carry over. `kind` is `functional`, unless it is a speed, security or privacy promise, which is `nonfunctional` with `applies_to` (propose it, the user confirms).
- **Checks.** Each `verify` command becomes an `enforced_by` test entry: find the test file and the test's name it runs; `run` is the old command. A `verify` you can't tie to a named test is listed in the conversion, not guessed.
- **Status.**
  - `not_started`: `not_built` everywhere, plus a `build` task, `todo`.
  - `prototyped`: `prototyped`, plus a `build` task, `prototyped`, that carries the feature's `branches`, `hold` and `review`.
  - `tests_pass`: `tests_pass`.
  - `proven`: `tests_pass` everywhere to start with; "Old proof" below decides which places become `proven`.
  - `blocked` with a question: a `decide` task, the question as `blocked_reason` and the old `options` as its `options` (if there were none, write the choices out and show them to the user). `blocked` on a failure: its task, `blocked`, with the same `blocked_reason`.
  - `depends_on` and `risky` move to the task. Old `depends_on` named features: point each at the task made for that feature, and drop any that named a feature already landed (it has no task).
- **Old proof.** Old `proven` dates have no commit.
  - On `tests`: run the named check now; if it passes, record today's date and the current commit, `by: check`. If it fails, the place is `tests_pass` and the failure is a bug.
  - On another place: the commit is the last one on the repo's main branch at or before the old date (`git rev-list -1 --before=<date> <main>`). Keep the old date, `by: user`, and the old review's answer as `answer`. If no answer was recorded, don't invent one: leave the place `tests_pass` and add a `chore` task with a pending `review` asking the user to confirm it again.
  - On a `reach: agent` place that an agent ran: the same commit and date, `by: agent`.
- **Reviews on landed work.** A `review` on a feature that had already landed (a pending try, a `wanted` note) moves to a `chore` task that serves the requirement, unchanged.
- **Bugs.** Each gains `breaks` and loses `branches` and `review`; if it had them, they move to a `fix` task for it.
- Old `hold`s and answers are carried over word for word.

Then:
1. Show the user the conversion: requirements with their areas and merges, tasks, changed bugs, and anything you couldn't map. Wait for their yes.
2. Write `requirements.json`, `tasks.json` (with `next` one above the highest task number) and `bugs.json`; copy `scripts/estack` in if it isn't there.
3. Run `scripts/estack files` and fix what it reports until the only failure left is the leftover old file. Delete `features.json`, run it again, and it must pass.
4. Commit if the home is a git repo (`chore: convert to requirements and tasks`), following its `lands` rule.

## Finish

Run `scripts/estack files` (it must pass) and show `scripts/estack map`. Then tell the user: what the project is, how many requirements (tests pass, proven, never run somewhere, unenforced), open tasks and bugs, what is waiting on them, the top three gaps, and the next command (usually `/estack:review`, then `/estack:harden` on the riskiest unenforced requirement).
