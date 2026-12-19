---
name: resume
description: >
  This skill should be used when the user runs /estack:resume, or at the start of a session
  says "pick up where we left off", "where were we", "catch up on this project", or "what's
  the state of things". Reads AGENTS.md, PROGRESS.md, requirements.json, tasks.json and
  bugs.json, checks them against what is really on disk, running and installed (including
  scripts/estack files), reports what drifted, and says what is waiting on the user.
metadata:
  version: "5.0.0"
---

# eStack resume

Start a session knowing what is true, not what the last session believed. Read-only: change nothing until the user says what to do about a drift.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`.

## 1. Read

Find the home. Read `AGENTS.md` in full (the approvals and rules bind this session), then `PROGRESS.md`, `requirements.json`, `tasks.json` and `bugs.json`. If there is no `requirements.json`, say so and suggest `/estack:adopt`; if the folder holds the older format instead, say the home needs converting by `/estack:adopt`.

## 2. Check it against reality

Run these in parallel; none of them changes anything.

- **The tracking files**: `scripts/estack files`. Report each failure, each `STALE` line and the `UNENFORCED` list as drift. Never run it with `--drop-stale` here; that is `/estack:check`.
- **Each repo**: current branch, uncommitted changes, commits not pushed, and whether main moved since `PROGRESS.md` was written (`git status -sb`, `git log --oneline <upstream>..`, `git log -1 --format=%cI`).
- **Each branch in a task's `branches`**: does it exist, and where is its tip. A branch of a task with a `hold` that has been merged is a drift to report first.
- **Each place agents can reach**: what is running and which build is installed, compared with "Running and installed". Use the commands the place's line in `AGENTS.md` gives.
- **The note's age**: `PROGRESS.md`'s "Updated" time against the newest commit in any repo. Commits newer than the note mean it may be stale.

Don't run the repos' checks here; that is `/estack:check`.

## 3. Report

Short, in this order:
1. **Drift**: each thing the files say that isn't so, with what is actually there. If nothing drifted, say that in one line.
2. **Where it stands**: what works, keeping "tests pass" and "proven" apart; what is unenforced; which tasks are in flight and where they stopped.
3. **Waiting on you**: counts by kind (to try, to decide, to approve) with task ids, worked out from `tasks.json`, and `/estack:review` to go through them.
4. **Next**: the next item in work order, and why that one.

Then fix `PROGRESS.md` for any drift the user confirms. Never "fix" a drift by changing the repos, a device or a running app to match the note.

## Rules

- A standing rule in `AGENTS.md` or a `hold` still applies even if the conversation that created it is gone. Don't ask the user to restate them.
- Don't raise anything `shelved`, `wont_fix` or `retired`.
- If the files contradict each other, say so and ask; don't pick one.
