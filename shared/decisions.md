# Deciding without the user (--figure-it-out)

For long runs while the user is away. Used by grind (the main session), builder (one item each), and refine (when it writes a task). Without `--figure-it-out`, stop and ask whenever a decision is the user's. With it:

## Decide by experiment

A choice qualifies only if a throwaway prototype can answer it with something measured or observed: which library handles the data size, which approach passes the tests, whether an API supports what's needed, which of two designs the reviewer and builder disagree on actually works. Then:

1. Build one throwaway prototype per option, in parallel, in a temporary directory outside the repo (never in a worktree or branch). Timebox each to about 15 minutes and the smallest code that answers the question.
2. Pick the option the evidence supports. If the evidence doesn't separate them, pick the simpler one that is easier to undo.
3. Record the decision (below) and continue.

## Never decide, even with the flag

- Product or preference questions no experiment settles (what the feature should do, naming, look and feel, scope, limits and caps, what happens in an edge state).
- Adding work: a new entry, a refactor, a tool or a check nobody asked for. Put it under "Suggestions" in the report.
- Anything in the "Can't undo" approval tier: risky merges, deploys, production data, migrations outside local dev, spending money, sending messages, repo settings.
- Changing a feature's `behavior`, or deleting or weakening a test.

For those, the item becomes `blocked` with the question as `blocked_reason` (a builder reports it as blocked; the main session records it), and work moves on to the next item instead of stopping.

## Record every decision

So the user can review and reverse it:
- In the PR, under "Decisions made without you": the question, the options, what each prototype showed, the pick, and how to reverse it.
- In `PROGRESS.md`, under "Decided while you were away": one line per decision with its PR link (main session only).
- Blocked entries that a decision unblocks go back to `not_started`.

The final report lists decisions first, then what's blocked waiting on the user.
