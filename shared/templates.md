# eStack templates

Fill in the angle brackets. Keep every file as short as the template.

## AGENTS.md

```markdown
# <Project>

<One line: what it is and who it's for.>

## Repos
- `<name>`: `<path from here>`. <What it is.> Check: `scripts/check`. lands: <pr | main>
- <One line per repo, in dependency order: what others build on first.>

## Places
- `tests`: the checks. reach: agent
- `<name>`: <what it is: a device, an operating system, a browser>. Gets a build by: `<command or steps>`. reach: <agent | user>

## Approvals
- <Standing approvals only the user writes, such as `install on the tablet: whenever a checked build is ready`. Agents read this section and never edit it.>

## Models
- reviewer: inherit
- pieces: opus medium
- research: sonnet low

## Rules code can't enforce
- <Only lines that a type, lint rule or test can't hold. Each says why.>
```

`CLAUDE.md` contains only `@AGENTS.md`.

When a lesson comes up, add a line under "Rules code can't enforce" only after deciding a type, lint rule or test can't hold it (see "Where a fix goes" in `shared/conventions.md`). Delete lines that code or checks now enforce.

## PROGRESS.md

```markdown
# Progress

Updated <ISO time>.

## Now
What works, in a few lines. Keep "tests pass" and "proven" apart.

## In flight
Per repo: the branch, what's uncommitted or unpushed, and exactly where the work stopped.

## Waiting on you
<n> to try, <n> to decide, <n> to approve: <ids>. Run `/estack:review`. Worked out from the entries each time; never edited by hand.

## Running and installed
- `<place>`: <which build, from which branch and commit, since when>. <What it replaced, and how to put that back.>

## Tried and failed
- <approach>: <what happened> (<id>)

## Next
The single most useful next step.
```

Overwrite, don't append: this file is the state, not a log. Git keeps the history when the home is a repo.

## scripts/check

One per repo, wrapping the commands the repo already uses. Safe to rerun, exits non-zero on failure, prints which step failed.

```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# 1. format check, lint and type check (cheapest first)
# 2. every test
# 3. the build, if a broken build wouldn't fail a test
```

- `scripts/check` runs everything. It is the last check before work lands.
- `scripts/check --changed` (optional) runs the same static checks on files changed since the main branch, then only the tests those changes affect. For use while working.
- A step that needs something this machine doesn't have (a toolchain, a device) prints `SKIPPED: <step>: <why>` and carries on; with `--strict` a skip fails the run. A skip is reported, never counted as a pass.

## Change description

For a pull request, or the body of the commit where a repo lands on main:

```markdown
## What
<id>: <one line>

## Evidence
- Tests fail without the change, pass with it: <test names>
- `scripts/check` and the verify command pass: <repos>
- Reviewer (not the author): no proven problems
- Not run: <what couldn't be checked, and why; or "nothing">

## Where fixes landed
Code: <types/invariants added>  Checks: <tests/lint rules added>  Prose: <lines added, and why code couldn't hold them>

## Needs your eyes
<Only if a check can't decide it: the steps to try, what good looks like, what was guessed or never run, where it is, how to undo it. Otherwise "none".>

## Risky?
<no / yes: why>
```
