# eStack

Keep a project's state in files instead of in a conversation: what exists, what is broken, what has only been tested versus actually shown to work, and what is waiting on you. Built for projects that span several repos and have to work on real devices.

## How it works

1. **Set up once**: `/estack:adopt` reads the project and writes the files.
2. **Start a session**: `/estack:resume` reads them, checks them against what is really on disk, running and installed, and tells you what is waiting on you.
3. **Try an idea**: `/estack:prototype` builds it fast on its own branches, with no tests, and writes down what you should try.
4. **Say how it went**: `/estack:review` walks you through everything only you can settle and records your answers.
5. **Make it solid**: `/estack:harden` adds types, invariants and tests, and has a different agent review it before it lands.
6. **Keep the record honest**: `/estack:log` adds a feature or a bug, `/estack:check` runs every repo's checks, `/estack:status` answers "what's left".
7. **Stop**: `/estack:handover` rewrites the progress note so the next session can carry on.

## Commands

| Command | What it does |
|---|---|
| `/estack:adopt` | Sets the files up on an existing project, one repo or several. Reads the code, history and READMEs, records what exists, marks anything it inferred, and adds a check script to each repo. |
| `/estack:resume` | Run at the start of a session. Reads the files, then checks them against reality: which branch each repo is on, what is uncommitted or unpushed, what is running and which build is installed where. Reports anything that drifted. Read-only. |
| `/estack:handover` | Rewrites `PROGRESS.md`: what works, what is in flight and exactly where it stopped, what is waiting on you, what is running and installed, what was tried and failed, what is next. |
| `/estack:status [repo, place, status or id]` | A table of features and bugs, from the files and never from memory. Says what stands between each item and proven. |
| `/estack:log <description>` | Adds or updates one feature or bug from a plain description, in the right shape. Also how you shelve something or put a hold on it. |
| `/estack:review [id]` | Shows what is waiting on you: things to **try**, choices to **decide**, and things to **approve**. One at a time, with the steps, what good looks like and what the agent wasn't sure of. Records your answer in your own words. Agents never answer for you. |
| `/estack:prototype [id or description]` | Makes a feature work as fast as possible on `proto/<id>` in each repo it touches. No tests, never merged. Shortcuts are marked `PROTO:` for harden to remove. |
| `/estack:harden [branch, feature id or bug id]` | Turns a prototype or an untested feature into a real one: code, then static checks, then minimal prose. Reviewed by a different agent before it lands. |
| `/estack:check [repo or id]` | Runs each repo's `scripts/check` and the entries' verify commands, and records the result against the features they prove. Says what was skipped and what the checks can't see. |

## Two kinds of finished

- **Tests pass**: the checks prove it.
- **Proven**: it has been shown to work in every place it has to, such as a real tablet or a Windows machine. For a place only you can reach, that takes your answer.

Code that has never run where it has to work is "tests pass" at most, however many tests it has. Every report keeps the two apart.

## Where a fix goes

Every problem is fixed at the highest layer that can hold it:

1. **Code**: better architecture, stronger types and invariants, clear boundaries.
2. **Static checks**: lint rules, tests, and formal verification where it pays off.
3. **Prose**: comments, `AGENTS.md`, rules. Only for what can't be enforced, and kept minimal.

A question for you is the same kind of last resort: agents ask only what no check can decide. How code is written and tested within that order is in `shared/principles.md`.

## Nobody checks their own work

- The session that wrote a change never reviews it. A fresh **reviewer** agent does, and reports only problems it proved by running something.
- **You** decide what no check can: how it feels, how it looks, whether it works on your device. No agent ever marks one of those as passed.
- Work with a **hold** on it never lands, whatever the checks say. Only you clear a hold.
- Installing on a device or restarting an app you use asks first, unless you wrote a standing approval.

## What it creates

In one place for the whole project, the **home**: the repo root, or for several repos the folder that holds them.

| File | Purpose |
|---|---|
| `features.json` | One entry per behavior: the repos it touches, status (`not_started` → `prototyped` → `tests_pass` → `proven`), branches, the command that proves it, where it has been proven, any hold, and a review note when only you can judge it |
| `bugs.json` | Expected vs saw, where it was seen, severity, regression test |
| `PROGRESS.md` | The handover note for the next session |
| `AGENTS.md` | The repos, the places, your standing approvals, and the few rules code can't enforce (`CLAUDE.md` points to it) |
| `scripts/check` in each repo | Every check that repo has, as one command |

## Requirements

`git`. The GitHub CLI (`gh`) only for repos that land changes by pull request.
