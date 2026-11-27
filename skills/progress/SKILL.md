---
name: progress
description: >
  This skill should be used when the user runs /estack:progress, or asks "where are we",
  "what's done", "what's left", "what's running", "what's next", "what's waiting on me", or
  "project status". Shows the architecture diagram colored by feature status, the work queue
  in order, bugs, running work, and anything waiting on the user, checked against GitHub.
  Read-only.
metadata:
  version: "0.4.0"
---

# eStack progress

Report where the project stands. Change nothing, except marking a feature or bug back to its real status when GitHub shows the file is wrong (say so in the report).

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`.

If `features.json` is missing, tell the user to run `/estack:plan` (new project) or `/estack:catch-up` (existing repo) and stop.

## Gather

1. `features.json`, `bugs.json`, `PROGRESS.md`, `docs/ARCHITECTURE.md`.
2. GitHub: open PRs and their checks (`gh pr list`, `gh pr checks`), recently merged PRs, and the latest CI run on `main`.
3. Running work: subagents started in this session that haven't reported, and draft PRs from builders that stopped.

## Check against reality

- A feature or bug marked `merged`/`fixed` whose PR isn't merged, or whose verify test now fails on `main` (from the latest CI run): flag it.
- A PR open for a feature still marked `not_started`: flag it.
- Correct the status in the files only when GitHub's state is unambiguous; otherwise flag and leave it.

## Report

1. **Architecture view**: the level-2 diagram from `docs/ARCHITECTURE.md`, with each part labeled or colored by its features: all merged, some in progress, or none started. Draw it with diagram-design per the Diagrams section of `shared/conventions.md`, with a status legend, and save it as `docs/diagrams/progress.html` (overwritten each run, not committed unless the user asks).
2. **Done**: merged features with PR links (collapse to a count if long).
3. **Running now**: active builders and reviewers, what each is doing.
4. **Up next, in order**: the queue as `shared/conventions.md` orders it, each with a one-line behavior and its parts.
5. **Bugs**: open bugs by severity, one line each.
6. **Blocked**: each blocked feature and exactly what it waits for.
7. **Waiting on you**: risky PRs to approve, proposed splits, style sign-off, unanswered plan decisions, unreproducible bugs needing detail.
8. **Mismatches**: anything from the reality check.

Keep it readable in under a minute. End with the single most useful next command.
