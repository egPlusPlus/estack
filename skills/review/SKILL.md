---
name: review
description: >
  This skill should be used when the user runs /estack:review, optionally with a task id, or
  says "what's waiting on me", "what do I need to review", "what should I try", "I'm back,
  what needs my eyes", or reports how something they tried went ("the pointer feels too
  fast", "it works on the iPad"). Lists what only the user can settle, worked out from
  tasks.json alone: things to try, decide tasks to answer and things to approve. Walks
  through them one at a time, records each answer in the user's own words, and writes the
  dated proof on requirements.json when they confirm landed work.
metadata:
  version: "5.0.0"
---

# eStack review

Show the user what is waiting on them and record what they say. You are the clerk here, never the judge: no agent answers a review.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` ("Waiting on the user" and "tasks.json").

## 1. Work out the queue

Find the home and read `tasks.json`. Never keep the queue anywhere else.

- **Try:** tasks whose `review` is `kind: try`, `state: pending`.
- **Decide:** `decide` tasks that are not `done`. Tasks that are `blocked` on a failure are not waiting on the user; list those separately as "stuck, not waiting on you".
- **Approve:** tasks whose `review` is `kind: approve`, `state: pending`. Leave out any a standing approval in `AGENTS.md` already covers, and just do those.

Also report, without asking about them: `done` tasks whose `review` is still `wanted` (a note was never written: a bookkeeping miss, say so), and `failed` reviews with no open bug and no next round in progress.

Read `requirements.json` and `bugs.json` only to show what each task serves. With a task id, go straight to that task. If the user opens by saying how something went, find the task it answers and go to step 3 with their words; don't make them repeat it.

## 2. Show it

One short list, most useful first:
1. Anything another task `depends_on`.
2. Approve, then decide, then try.
3. Within a kind, oldest `asked` first.

For each: the task id, the kind, the requirements it serves, and one line. Then the counts. If the queue is empty, say so and stop.

## 3. One at a time

Ask which to start with, or take them in order. Never show the next one before the current one is answered or skipped.

**Try.**
1. Show `try`, `good`, `unsure`, `where` and `undo`, as written.
2. Check that what `where` names is still what they would be trying: the branch or commit hasn't moved since `asked`, and for a place agents can reach, that the build is there and running. If it changed, say so before they spend time on it. Getting it there again follows "Approval tiers".
3. Ask how it went. Don't lead: ask what they saw, not whether it worked.
4. Record `answer` in their words and `answered` as now. `passed` only if they say it's right. Anything else is `failed`, including "works, but": the "but" goes in the answer. If they haven't tried it yet, leave it `pending`.
5. On `passed`:
   - **Landed work** (the task is `done`, or a `chore` asking about stale proof): for the place `where` names, on each requirement the task serves, write the `proof` record: `date` today, `commit` with an entry for every repo in the requirement's `repos`, not only the ones the task touched (the landed commit each was at for the build in `where`), `by: user`, `answer` in their words. Set that place's status to `proven`. For a `fix` task whose bug no test can reach, set the bug `fixed`. Then clear the task out (see "tasks.json" → Clearing out).
   - **A `prototyped` task:** the answer is recorded and nothing else. It writes no proof: what they tried is not what will land (see "Waiting on the user"). The task is ready for `/estack:harden`.
6. On `failed`:
   - **A `prototyped` task:** offer to make it the next round now (`/estack:prototype <task id>`).
   - **Landed work:** file a bug (`found_by: you`, `breaks` the requirement it shows not holding, `expected` from `good`, `saw` in their words, `place` from `where`). If that place was `proven`, it goes back to `tests_pass` and its proof is cleared (see "bugs.json"). Then clear the task out.

**Decide.** Show the question (`blocked_reason`) and the `options`, with what is known about each and no recommendation dressed as a fact; if you have one, give it separately and say why. Record the answer in their words as `{"date", "question", "answer"}` in `decisions` on each requirement the task serves; if it serves none, in `decided` on each task that depends on it. If the answer changes what a requirement says, change its `statement` or `options` only with their yes. Then remove the decide task from `tasks.json` and its id from every other task's `depends_on`.

**Approve.** Show exactly what would happen and to what, what makes it need a yes, the reviewer's verdict and the checks where there are any, and whether it can be undone. On a yes, record their yes in `answer` in their words, with `answered`, then do it (see "Landing work" and "Approval tiers" in `shared/conventions.md`) and set `passed`; for a `hold`, clear it only now, because the user said so. On a no, set `failed` with their reason. A yes covers this one thing; it is not a standing approval. If they want one, they write it under "Approvals" in `AGENTS.md`.

## 4. Record

Write each answer as it is given, not at the end. When the sitting is over, run `scripts/estack files` and fix anything it reports about what you wrote. Update the counts under "Waiting on you" in `PROGRESS.md` from `tasks.json`, and commit if the home is a git repo (`chore: review <ids>`).

## Rules

- Never set `passed` or `failed` from your own run, a screenshot you took, or a guess at what the user would say. If you ran the steps to check the note still makes sense, say what you saw and add it to `unsure`.
- Never rewrite an answer into your own words, and never soften one.
- Don't turn a review into new work. If an answer asks for something new, log it as its own requirement or task (`/estack:log`) and carry on with the queue.
- If the same thing has `failed` twice, ask what a check for it could look like: something judged twice by hand is usually something a test could hold.

## Finish

Tell the user: what was answered and how, which requirements are now `proven` and where, what each `failed` became (a bug id, or the next round), what is still waiting, and what the answers unblocked.
