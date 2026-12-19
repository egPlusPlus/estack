# eStack conventions

Every `/estack:*` command follows these rules. Read this file before acting.

## Where a fix goes

Agents copy what already exists and take the shortest path, so make the easy thing the right thing. Every problem, mistake or lesson is fixed at the highest layer that can hold it, in this order:

1. **Code.** Better architecture, stronger types, invariants and clear boundaries, so the problem can't happen again. Remove the shortcut rather than documenting it.
   - **Parse at the edges.** Outside data (network, IPC, files, config, environment, model output) is untyped until a parse function turns it into a named domain type, where it enters. Past that point, trust the type.
   - **Make invalid states impossible.** One shape per state instead of flags and optional fields. Values that share a primitive but mean different things get their own types.
   - **Pure core, thin shell.** Decisions live in plain functions that take domain types and don't touch the framework or the platform.
   - **One owner, narrow interface.** Each part has one owner and exposes as little as it can.
2. **Static checks.** Lint rules, type checks, tests, and formal verification where a concurrency or state-machine bug would be costly.
3. **Prose.** Comments, `AGENTS.md` lines, rules, only for what can't be enforced and needs judgment. One line that says why.

Before writing prose, say why layers 1 and 2 can't hold it. A question for the user (see "Waiting on the user") is the same kind of last resort: ask only what no check can decide.

## The home

A project is one repo or several that ship together. Its tracking files live in one place, the **home**, never copied into each repo:

- One repo: the home is the repo root.
- Several repos: the home is the folder that holds them, or a small repo of its own beside them. A home that is a git repo keeps the history of every answer and status; prefer one.

`AGENTS.md` in the home lists the repos and the places. Every command starts by finding the home: the nearest folder at or above the working directory that has `features.json`.

| File | Purpose |
|---|---|
| `features.json` | The work list: one entry per behavior. |
| `bugs.json` | Broken behavior. |
| `PROGRESS.md` | The handover note: what works, what's in flight, what's waiting on the user, what's running and installed where, dead ends, what's next. Under about 50 lines; overwrite stale content. |
| `AGENTS.md` | The repos, the places, the user's standing approvals, and the few working rules code and checks can't enforce. `CLAUDE.md` contains only `@AGENTS.md`. |
| `scripts/check` in each repo | Every check that repo has, as one command. Checking is code, not instructions. |

Templates are in `shared/templates.md`.

Only the main session writes the tracking files; subagents report back and the main session records. Write them when the fact becomes true, in the same step as the work, never saved up for the end of the session: a session can end without warning. If the home is a git repo, commit each change (`chore: status <ids>`), following that repo's `lands` rule.

## Repos and places

`AGENTS.md` names them once, and entries refer to them by name.

- **Repos**: name, path from the home, what it is, its check command, and how changes land: `lands: pr` (a pull request the user or CI lets through) or `lands: main` (commits go straight to the main branch). Follow the repo's rule; never loosen one.
- **Places**: where a behavior has to be shown to work. `tests` always exists and means the checks. The rest are real things: a device, an operating system, a browser, an account. Each says what it is, how a build gets there, and whether agents can reach it (`reach: agent`, or `reach: user` when only the user can run or judge it there).

## features.json

An array of entries:

```json
{
  "id": "pointer-01",
  "behavior": "With a mouse attached, the pointer stays inside the session view and the tablet's dock never appears",
  "repos": ["client"],
  "depends_on": ["session-04"],
  "risky": false,
  "status": "prototyped",
  "branches": {"client": "proto/pointer-01"},
  "verify": {"client": null},
  "prove_on": ["tests", "tablet"],
  "proven": {"tests": null, "tablet": null},
  "hold": null,
  "review": null
}
```

- `id`: area prefix and number. Stable, never reused.
- `behavior`: one observable outcome someone could check, never a task.
- `repos`: every repo the behavior needs a change in. A feature that spans repos is still one entry: its parts land together or not at all.
- `risky`: true if it touches auth, pairing, keys or secrets, data deletion, payments, a wire format other versions must read, or anything the user named as risky. Risky work never lands without the user's yes.
- `status`: `not_started` → `prototyped` (works on its branches, no tests) → `tests_pass` (hardened, checks pass, landed) → `proven` (shown to work in every place in `prove_on`). Also `blocked`, with `blocked_reason`.
- `branches`: per repo, the branch holding the work, once there is one. Always read it from here; never assume a name.
- `verify`: per repo, the exact command, runnable from that repo's root, whose tests prove the behavior. `null` means untested there.
- `prove_on`: the places where it has to be shown to work. `["tests"]` when the checks can prove all of it.
- `proven`: per place, the date it was shown there, or `null`. For `tests`, set by `/estack:check` or harden when `verify` passes. For a `reach: user` place, set only by the user's answer in `/estack:review`. For a `reach: agent` place, set by the session that ran it there, with what it ran in `PROGRESS.md`.
- `hold` (optional): why the work must not land yet, in the user's words (for example "experiment, do not merge"). While it is set, nothing merges those branches, whatever the checks say. Only the user clears it.
- `review`: see "Waiting on the user".
- `reference` (optional): a path to existing code that shows the behavior. Port the behavior from it; never copy its shortcuts.
- `inferred` (optional): true when adopt wrote the entry from reading the code and the user hasn't confirmed it.

**"Tests pass" and "proven" are different claims.** Code that has never run in a place it has to work in is `tests_pass` at most, however many tests it has. Every report keeps the two apart: "tests pass, never run on Windows", never "done".

## bugs.json

```json
{
  "id": "bug-007",
  "title": "Reply audio cuts off after 30 s",
  "expected": "The whole reply plays",
  "saw": "Audio stops at 30 s; log shows 'pipe closed'",
  "repro": "Ask a question with a long answer",
  "repos": ["host"],
  "place": "mac",
  "severity": "high",
  "found_by": "you",
  "status": "open",
  "confirmed": true,
  "regression_test": null,
  "branches": {},
  "review": null
}
```

- `severity`: `critical`, `high`, `medium`, `low`. A flaky test (passes and fails on the same code) is at least `high`. Fix its cause; never skip or retry it into passing.
- `found_by`: `you`, `log`, `review`, `check`, `harden`, `adopt`.
- `place`: where it was seen.
- `status`: `open` → `fixed`. Also `blocked`. `wont_fix` and `shelved` only when the user says so; a shelved bug is never raised again unasked.
- `confirmed`: `false` for a concern nobody has reproduced, with `prove_by`, the step that would prove it. Proving it sets `true` and a real severity; disproving it closes it as `wont_fix` with the evidence.
- `regression_test`: the exact command that runs the test proving the fix. A bug can't be `fixed` without one that failed before the fix and passes after, unless no test can reach it (a feel, a real device): then it carries a `review`, and the user's answer closes it.

## Waiting on the user

Some things no check can decide: how something feels or looks, whether it works in a place agents can't reach, a choice that is the user's. Those wait in one queue, which `/estack:review` shows and works through. The queue is never a second file: it is worked out from the entries, so it can't drift from them.

| Kind | What's waiting | Where it's recorded |
|---|---|---|
| **Try** | The user uses it and says how it went | The entry's `review`, `kind: try`, `state: pending` |
| **Decide** | A product or preference choice | A `blocked` entry whose `blocked_reason` is the question, with the choices in `options` |
| **Approve** | Something only the user can allow: landing risky work, clearing a `hold`, an install or restart with no standing approval | The entry's `review`, `kind: approve`, `state: pending` |

**Only what needs a person.** If a test, a screenshot comparison or a measurement can prove it, write that instead. A queue of forty items goes unread.

An entry in `features.json` or `bugs.json` may carry a `review`:

```json
"review": {
  "kind": "try",
  "state": "pending",
  "try": ["Start a session from the tablet", "Push the pointer against the bottom edge"],
  "good": "The pointer stops at the edge and the tablet's own dock never appears",
  "unsure": "The speed curve is a guess; scrolling while locked was never run",
  "where": "tablet: build from proto/pointer-01, installed 2026-12-18",
  "undo": "Install the build from main",
  "asked": "<ISO time>",
  "answer": null,
  "answered": null
}
```

- `state`: `wanted` (the entry will need the user's eyes; nothing is built yet, and only `good` is filled) → `pending` (built and waiting) → `passed` or `failed`.
- `try`: the steps, written so the user can follow them cold, days later, without this conversation. For `kind: approve`, the one thing being asked, and what it would change.
- `good`: what they should see if it works. One observable outcome, like `behavior`.
- `unsure`: what was guessed or never run. Say it plainly; this is where the user should look hardest.
- `where`: the place, and the branch or build that is there.
- `undo`: how to put things back if it's wrong.
- `answer`: the user's own words, never a summary and never an agent's opinion. `answered`: when.
- `history` (optional): earlier rounds, each `{"asked", "answer", "answered", "state"}`, appended when a `failed` review is fixed and asked again.

Rules:
- **Write the note when the work is finished,** in the same step that records the work, while the details are known. A note written later is a guess.
- **A review never replaces a check, and a check never replaces a review.** The checks set `proven.tests`; the user's `passed` sets `proven` for the place they tried it in.
- **Agents never answer.** No agent sets `passed` or `failed`. An agent's own run of the steps is evidence for `unsure`, not an answer.
- **`failed` becomes work.** For a `prototyped` entry, the answer is the next round of the prototype. For a landed entry, file a bug (`found_by: you`, `saw` in the user's words).
- **A changed build asks again.** If what the user tried changes in a way that could change what they saw, move the old round to `history` and set `pending` with a fresh note.
- **Waiting never stops the work.** Carry on with whatever doesn't depend on the answer.

## Work order

When picking what's next:
1. `critical` and `high` bugs.
2. `failed` reviews: the user already said what's wrong.
3. `prototyped` features whose review `passed` (hardening finished work beats starting new work).
4. The next `not_started` feature whose `depends_on` have all landed, in file order.
5. `medium` and `low` bugs, between features.

Skip anything with a `hold`, anything `blocked`, and anything shelved. The user can always override the order.

## Checking work

- Only checks and the user decide "done": `scripts/check`, the `verify` command, CI where a repo has it, and the user's answer in a place only they can reach. Never an agent's confidence.
- Agents never check their own work. The session that wrote a change never reviews it; a fresh `reviewer` agent does, before it lands.
- Tests use specific assertions and never ask a model whether output is good.
- Never weaken, skip or delete a test to make it pass. If a test looks wrong, stop and ask.
- If the same failure appears twice, write down the assumption every attempt shared and test it directly. Stop after about five attempts, record what was tried in `PROGRESS.md` under "Tried and failed", and ask.
- Report what ran and what didn't. A check that couldn't run is said so, with why.

## Landing work

1. `scripts/check` and the entry's `verify` commands pass in every repo it touches, and the reviewer's verdict is clean.
2. No `hold`. If the entry is `risky`, the user has said yes to this change, or a standing approval under "Approvals" covers it.
3. Land it the way each repo's `lands` rule says. A feature that spans repos lands in dependency order (what others build on first), and isn't recorded as landed until every part is.
4. Record it: `status`, `verify`, `proven.tests`, and `PROGRESS.md`.

## Models

`AGENTS.md` has a "Models" section, one line per role: a model (`opus`, `sonnet`, `haiku`, `fable`, or `inherit` for the main session's model) and an effort (`low`, `medium`, `high`, `xhigh`). When the section or a line is missing:

| Role | Default | What it does |
|---|---|---|
| reviewer | `inherit` | Reviews a change it didn't write |
| pieces | `opus medium` | Subagents that write well-specified code against an interface that already exists |
| research | `sonnet low` | Read-only subagents that answer questions with file:line references |

## Approval tiers (by how hard a mistake is to undo)

| Undo cost | Examples | Rule |
|---|---|---|
| Easy | Editing code and tests on a branch, running checks, local git, building | Proceed |
| Cleanup | Installing dependencies, pushing branches, opening PRs, landing non-risky work once checks and review pass | Proceed, and report it |
| Interrupts the user | Installing a build on a device, quitting or restarting an app the user may be using, changing a setting on their machine | Ask first, unless a standing approval under "Approvals" covers it. Either way say what was replaced, and record it under "Running and installed" in `PROGRESS.md` |
| Can't undo | Landing `risky` work, clearing a `hold`, anything that breaks a pairing or deletes data, releases, sending messages, spending money, creating repos, changing repo settings, force-push | Ask the user first, every time |

Standing approvals are lines the user wrote under "Approvals" in `AGENTS.md`. Agents read that section and never write or edit it. An approval covers what it says and nothing near it.

Stop only the programs you started. Never ask the user to paste a secret into chat. Secrets live in the OS keychain or a git-ignored `.env`.
