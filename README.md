# eStack

Keep a project's state in files instead of in a conversation: what the product does and promises, what there is to do, what is broken, what has only been tested versus actually shown to work, and what is waiting on you. Built for projects that span several repos and have to work on real devices.

## How it works

1. **Set up once**: `/estack:adopt` reads the project and writes the requirements, tasks and bugs it finds.
2. **Start a session**: `/estack:resume` reads the files, checks them against what is really on disk, running and installed, and tells you what is waiting on you.
3. **Try an idea**: `/estack:prototype` builds a task fast on its own branches, with no tests, and writes down what you should try.
4. **Say how it went**: `/estack:review` walks you through everything only you can settle and records your answers.
5. **Make it solid**: `/estack:harden` adds types, invariants and tests, and has a different agent review it and try to break it before it lands.
6. **Keep the record honest**: `/estack:log` adds a requirement, a task or a bug, `/estack:check` runs every check, `/estack:status` shows what the product does and what is left.
7. **Stop**: `/estack:handover` rewrites the progress note so the next session can carry on.

## Commands

| Command | What it does |
|---|---|
| `/estack:adopt` | Sets the files up on an existing project, one repo or several. Reads the code, history and READMEs, records what the product does, marks anything it inferred, and adds a check script to each repo. Also converts a home from an older version. |
| `/estack:resume` | Run at the start of a session. Reads the files, then checks them against reality: which branch each repo is on, what is uncommitted or unpushed, what is running and which build is installed where. Reports anything that drifted. Read-only. |
| `/estack:handover` | Rewrites `PROGRESS.md`: what works, what is in flight and exactly where it stopped, what is waiting on you, what is running and installed, what was tried and failed, what is next. |
| `/estack:status [repo, place, status or id]` | The feature map (what the product does, how it is enforced, and how sure we are in each place) and what there is to do, from the files and never from memory. Can write the map as `FEATURES.md`. |
| `/estack:log <description>` | Adds or updates one requirement, task or bug from a plain description, in the right shape. Also how you shelve something or put a hold on it. |
| `/estack:review [id]` | Shows what is waiting on you: things to **try**, choices to **decide**, and things to **approve**. One at a time, with the steps, what good looks like and what the agent wasn't sure of. Records your answer in your own words. Agents never answer for you. |
| `/estack:prototype [task id or description]` | Makes a task work as fast as possible on `proto/<task id>` in each repo it touches. No tests, never merged. Shortcuts are marked `PROTO:` for harden to remove. |
| `/estack:harden [branch, task id, requirement id or bug id]` | Turns a prototype or untested code into a real one: code, then static checks, then minimal prose. Reviewed by a different agent before it lands. |
| `/estack:check [repo or id]` | Runs the tracking-file check, each repo's `scripts/check`, the requirements' named checks and the security violations, and records what they prove. Says what was skipped and what the checks can't see. |

## What the product does, and what there is to do

- **Requirements** say what the product does and promises. They last. **Tasks** are the work to get there. They end, and are cleared out when done.
- **The feature map** is worked out from the requirements: **Features** (what it does) and **Guarantees** (what must stay true of it: speed, security, privacy), grouped by area, with status per place.
- Each requirement shows what keeps it true, strongest first: a **test**, a **measurement**, your **confirmation** on a device, or a written **rule**. With none of these it is **unenforced**, and the map says so.
- **Stale proof**: when the code behind a proven requirement changes, the proof no longer covers it, and it drops back to "tests pass" until it is shown again.
- **Violations** are small patches that break a requirement on purpose. If its test still passes with one applied, the test is hollow.

## Two kinds of finished

- **Tests pass**: the checks prove it.
- **Proven**: it has been shown to work in every place it has to, such as a real tablet or a Windows machine, at a known commit. For a place only you can reach, that takes your answer.

Code that has never run where it has to work is "tests pass" at most, however many tests it has. Closing a task never proves anything. Every report keeps the two apart.

## Where a fix goes

Every problem is fixed at the highest layer that can hold it:

1. **Code**: better architecture, stronger types and invariants, clear boundaries.
2. **Static checks**: lint rules, tests, and formal verification where it pays off.
3. **Prose**: comments, `AGENTS.md`, rules. Only for what can't be enforced, and kept minimal.

A question for you is the same kind of last resort: agents ask only what no check can decide. How code is written and tested within that order is in `shared/principles.md`.

## Nobody checks their own work

- The session that wrote a change never reviews it. A fresh **reviewer** agent does, and reports only problems it proved by running something.
- The reviewer, who has not read the test, writes the violations from the requirement's wording, so the test is tried by someone it wasn't written for.
- **You** decide what no check can: how it feels, how it looks, whether it works on your device. No agent ever marks one of those as passed.
- Work with a **hold** on it never lands, whatever the checks say. Only you clear a hold.
- Installing on a device or restarting an app you use asks first, unless you wrote a standing approval.

## What it creates

In one place for the whole project, the **home**: the repo root, or for several repos the folder that holds them.

| File | Purpose |
|---|---|
| `requirements.json` | What the product does and promises: area, statement, options, status per place (`not_built` → `prototyped` → `tests_pass` → `proven`), the proof behind each `proven`, and what enforces it |
| `tasks.json` | What there is to do: the requirements each task serves, branches, any hold, and a review note when only you can judge it |
| `bugs.json` | The requirement it breaks, expected vs saw, where it was seen, severity, regression test |
| `PROGRESS.md` | The handover note for the next session |
| `AGENTS.md` | The repos, the places, your standing approvals, and the few rules code can't enforce (`CLAUDE.md` points to it) |
| `scripts/estack` | Checks the tracking files, prints the feature map, runs the violations |
| `violations/` | Patches that break a requirement on purpose, one folder per requirement |
| `FEATURES.md` | The feature map as a page. Generated; never edited by hand |
| `scripts/check` in each repo | Every check that repo has, as one command |

## Requirements

`git`, and `python3` for `scripts/estack`. The GitHub CLI (`gh`) only for repos that land changes by pull request.
