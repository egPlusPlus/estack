---
name: resume
description: >
  This skill should be used when the user runs /estack:resume, or at the start of a session
  says "pick up where we left off", "where were we", "catch up on this project", or "what's
  the state of things". Reads the handover files, checks them against what is really on disk,
  running and installed, reports what drifted, and says what is waiting on the user.
metadata:
  version: "1.0.0"
---

# eStack resume

Start a session knowing what is true, not what the last session believed. Read-only: change nothing until the user says what to do about a drift.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`.

## 1. Read

Find the home. Read `AGENTS.md` in full (the approvals and rules bind this session), then `PROGRESS.md`, `features.json` and `bugs.json`. If there is no `features.json`, say so and suggest `/estack:adopt`.

## 2. Check it against reality

Run these in parallel; none of them changes anything.

- **Each repo**: current branch, uncommitted changes, commits not pushed, and whether main moved since `PROGRESS.md` was written (`git status -sb`, `git log --oneline <upstream>..`, `git log -1 --format=%cI`).
- **Each branch named in an entry**: does it exist, and where is its tip. A `hold` branch that has been merged is a drift to report first.
- **Each place agents can reach**: what is running and which build is installed, compared with "Running and installed". Use the commands the place's line in `AGENTS.md` gives.
- **The note's age**: `PROGRESS.md`'s "Updated" time against the newest commit in any repo. Commits newer than the note mean it may be stale.

Don't run the checks here; that is `/estack:check`.

## 3. Report

Short, in this order:
1. **Drift**: each thing the files say that isn't so, with what is actually there. If nothing drifted, say that in one line.
2. **Where it stands**: what works, keeping "tests pass" and "proven" apart; what is in flight and where it stopped.
3. **Waiting on you**: counts by kind (to try, to decide, to approve) with ids, worked out from the entries, and `/estack:review` to go through them.
4. **Next**: the next item in work order, and why that one.

Then fix `PROGRESS.md` for any drift the user confirms. Never "fix" a drift by changing the repos, a device or a running app to match the note.

## Rules

- A standing rule in `AGENTS.md` or a `hold` still applies even if the conversation that created it is gone. Don't ask the user to restate them.
- Don't raise anything `shelved` or `wont_fix`.
- If the files contradict each other, say so and ask; don't pick one.
