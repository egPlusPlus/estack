---
name: handover
description: >
  This skill should be used when the user runs /estack:handover, or says "write the
  handover", "update the progress note", "I'm stopping for today", "wrap up for the next
  session", or "save where we are". Rewrites PROGRESS.md from the real state of the repos and
  the entries, so a new session can carry on without this conversation.
metadata:
  version: "1.0.0"
---

# eStack handover

Leave the project so that a session with no memory of this one can carry on. The test: could someone who reads only the home's files tell what is true, what is unfinished, and what to do next?

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` and the `PROGRESS.md` template in `shared/templates.md`.

## 1. Bring the entries up to date first

`PROGRESS.md` summarises the entries; it never holds a fact they lack. Go back over this session and record anything not yet written:
- Work done: `status`, `branches`, `verify`, `proven`.
- Bugs seen and not filed; concerns nobody proved (`confirmed: false` with `prove_by`).
- Anything the user was asked and hasn't answered: a `review` with `state: pending`, or a `blocked_reason`, written so they can act on it cold.
- Anything the user answered: their words, in `answer`.
- Anything the user set aside: `shelved`. Anything they said must not land: `hold`, in their words.
- A standing instruction the user gave this session ("always ask before…", "you may install whenever…"): show them the line and ask them to add it to "Approvals" or "Rules code can't enforce" in `AGENTS.md`. Approvals are theirs to write; never add one yourself.

## 2. Look, don't remember

For each repo: branch, uncommitted changes, unpushed commits. For each place agents can reach: what is running and installed. Write what is there, not what you recall doing.

## 3. Rewrite PROGRESS.md

From the template, overwriting. Under about 50 lines.
- **Now**: what works. "Tests pass" and "proven" kept apart, and anything never run somewhere said plainly.
- **In flight**: per repo, the branch and exactly where the work stopped: the next edit, the failing test, the command that was about to run.
- **Waiting on you**: counts and ids, worked out from the entries.
- **Running and installed**: each place, which build, what it replaced, how to put that back. Include anything left running that isn't the normal build.
- **Tried and failed**: approaches that didn't work and why, so nobody repeats them. Drop ones that no longer matter.
- **Next**: one step.

Leave out anything the repos already record (what a commit did, how the code is laid out) and anything only this conversation needed.

## 4. Save

If the home is a git repo, commit (`chore: handover`), following its `lands` rule. Say if anything in any repo is uncommitted or unpushed; don't commit or push work in the repos without being asked.

## Finish

Tell the user in a few lines: what was recorded, what is waiting on them, anything left running or uncommitted, and that the next session starts with `/estack:resume`.
