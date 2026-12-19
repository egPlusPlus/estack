---
name: review
description: >
  This skill should be used when the user runs /estack:review, optionally with an id, or
  says "what's waiting on me", "what do I need to review", "what should I try", "I'm back,
  what needs my eyes", or reports how something they tried went ("the pointer feels too
  fast", "it works on the iPad"). Lists what only the user can settle, worked out from
  features.json and bugs.json: things to try, choices to decide and things to approve. Walks
  through them one at a time and records each answer in the user's own words.
metadata:
  version: "1.0.0"
---

# eStack review

Show the user what is waiting on them and record what they say. You are the clerk here, never the judge: no agent answers a review.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` ("Waiting on the user").

## 1. Work out the queue

Find the home and read `features.json` and `bugs.json`. Never keep the queue anywhere else.

- **Try:** entries whose `review` is `kind: try`, `state: pending`.
- **Decide:** `blocked` entries whose `blocked_reason` is a question for the user. Leave out the ones blocked on a failure; list those separately as "stuck, not waiting on you".
- **Approve:** entries whose `review` is `kind: approve`, `state: pending`. Leave out any a standing approval in `AGENTS.md` already covers, and just do those.

Also report, without asking about them: landed entries whose `review` is still `wanted` (a note was never written: a bookkeeping miss, say so), and `failed` reviews with no open bug or work in progress.

With an id, go straight to that entry. If the user opens by saying how something went, find the entry it answers and go to step 3 with their words; don't make them repeat it.

## 2. Show it

One short list, most useful first:
1. Anything another open entry `depends_on`.
2. Approve, then decide, then try.
3. Within a kind, oldest `asked` first.

For each: the id, the kind, and one line. Then the counts. If the queue is empty, say so and stop.

## 3. One at a time

Ask which to start with, or take them in order. Never show the next one before the current one is answered or skipped.

**Try.**
1. Show `try`, `good`, `unsure`, `where` and `undo`, as written.
2. Check that what `where` names is still what they would be trying: the branch hasn't moved since `asked`, and for a place agents can reach, that the build is there and running. If it changed, say so before they spend time on it. Getting it there again follows "Approval tiers".
3. Ask how it went. Don't lead: ask what they saw, not whether it worked.
4. Record `answer` in their words and `answered` as now. `passed` only if they say it's right; then set `proven` for that place to today, and `status: proven` if every place in `prove_on` now has a date. Anything else is `failed`, including "works, but": the "but" goes in the answer. If they haven't tried it yet, leave it `pending`.
5. On `failed`: for a `prototyped` entry, offer to make it the next round now. For a landed entry, file a bug (`found_by: you`, `expected` from `good`, `saw` in their words).

**Decide.** Show the question and the `options`, with what is known about each and no recommendation dressed as a fact; if you have one, give it separately and say why. Record the answer in the entry as `decided`, clear `blocked_reason`, and set the status back to what it was before it was blocked. If the answer changes what the feature should do, change `behavior` only with their yes.

**Approve.** Show exactly what would happen and to what, what makes it need a yes, the reviewer's verdict and the checks where there are any, and whether it can be undone. On a yes, do it (see "Landing work" and "Approval tiers" in `shared/conventions.md`) and set `passed`. On a no, set `failed` with their reason. A yes covers this one thing; it is not a standing approval. If they want one, they write it under "Approvals" in `AGENTS.md`.

## 4. Record

Write each answer as it is given, not at the end. When the sitting is over, update the counts under "Waiting on you" in `PROGRESS.md` from the entries, and commit if the home is a git repo (`chore: review <ids>`).

## Rules

- Never set `passed` or `failed` from your own run, a screenshot you took, or a guess at what the user would say. If you ran the steps to check the note still makes sense, say what you saw and add it to `unsure`.
- Never rewrite an answer into your own words, and never soften one.
- Don't turn a review into new work. If an answer asks for something new, log it as its own entry (`/estack:log`) and carry on with the queue.
- If the same thing has `failed` twice, ask what a check for it could look like: something judged twice by hand is usually something a test could hold.

## Finish

Tell the user: what was answered and how, what each `failed` became (a bug id, or the next round), what is still waiting, and what the answers unblocked.
