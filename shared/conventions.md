# eStack conventions

Every `/estack:*` command follows these rules. Read this file before acting.

## Where a fix goes

Agents copy what already exists and take the shortest path, so make the easy thing the right thing. Every problem, mistake or lesson is fixed at the highest layer that can hold it, in this order:

1. **Code.** Better architecture, stronger types, invariants and clear boundaries, so the problem can't happen again. Remove the shortcut rather than documenting it.
   - **Parse at the edges.** Outside data (requests, IPC, files, config, environment, database rows, model output) is untyped until a parse function turns it into a named domain type, where it enters. Past that point, trust the type: no second check, no defensive null test.
   - **Make invalid states impossible.** One shape per state instead of flags and optional fields. Give values that share a primitive but mean different things (two kinds of id) their own types. When a schema owns a shape, derive the type from it instead of writing a copy.
   - **Pure core, thin shell.** Decisions live in plain functions that take domain types and don't touch the framework. Handlers and components only wire things together.
   - **One owner, narrow interface.** Each part has one owner and exposes as little as it can.
   Language skills (such as `skills/typescript`) show what these look like in that language.
2. **Static checks.** Lint rules, type checks, tests, CI, and formal verification (such as TLA+) where a concurrency or state-machine bug would be costly. These catch problems before they run and cost almost no tokens.
3. **Prose.** Comments, `AGENTS.md` lines, rules and skills, only for what can't be enforced and needs judgment. Keep it minimal: one line that says why, never a paragraph that restates the code.

Before writing prose, say why layers 1 and 2 can't hold it.

## Files in the user's repo

| File | Purpose |
|---|---|
| `features.json` | The work list. Written by refine, plan, prototype, harden, grind and brownfield, always from the main session. |
| `bugs.json` | Broken behavior. Written by the main session (harden, grind, brownfield). observe proposes entries and writes them only after the user agrees. |
| `PROGRESS.md` | Short handoff note: current state, what's in flight, dead ends, what's next. Under about 40 lines; overwrite stale content. |
| `AGENTS.md` | The few working rules code and checks can't enforce. `CLAUDE.md` contains only `@AGENTS.md`. |
| `scripts/start`, `scripts/restart`, `scripts/check`, `scripts/check-trace` | Running and checking the app is code, not instructions. |
| `compose.observability.yaml` | The observability container (see `shared/observability.md`). |

Templates are in `shared/templates.md`.

## features.json

An array of entries:

```json
{
  "id": "voice-02",
  "behavior": "Releasing the talk key plays the first audio of the reply within 2 s",
  "depends_on": ["voice-01"],
  "risky": false,
  "kind": "feature",
  "status": "not_started",
  "branch": null,
  "verify": null,
  "pr": null
}
```

- `id`: area prefix and number. Stable, never reused.
- `behavior`: one observable outcome someone could check, never a task, proved by one `verify` command. If it needs two verify commands, it's two entries.
- `risky`: true if it touches auth, payments, migrations, data deletion, secrets, or anything the user named as risky. Risky PRs wait for the user's approval to merge.
- `status`: `not_started` → `prototyped` (works on its `branch`, no tests) → `in_review` (hardened PR open) → `merged`. Also `blocked`, with `blocked_reason`, set by the main session when a stop rule fires or the item needs something only the user can give.
- `branch`: the branch holding the work, once there is one (`proto/<id>`, `feat/<id>`, or an existing branch adopted by brownfield). Always read it from here; never assume the name.
- `kind` (optional): `feature` (the default when absent) or `refactor`. A refactor changes how code is built, not what it does. Its `behavior` is a structural end state a command can measure plus "the existing tests pass unchanged" (for example "0 imports of `legacyStore` outside `src/store/`, enforced by a lint rule, and the existing tests pass unchanged"), and its `verify` command fails before the refactor and passes after. Builders follow `skills/refactoring` for these entries, on the same `feat/<id>` branches, with commits named `refactor(<id>): ...`.
- `effort` (optional): the builder's reasoning effort for this entry, `low`, `medium`, `high` or `xhigh`, overriding the builder line under "Models" in `AGENTS.md` (see "Models" below). refine and plan propose it.
- `reference` (optional): a path to existing code that shows the behavior, such as a prototype folder. Builders port the behavior from it; they never copy its shortcuts.
- `verify`: the exact command, runnable from the repo root, whose tests prove the behavior. Set by harden, except for `refactor` entries: their measuring command exists before any code, so refine or plan sets it when writing the entry. A `merged` entry with `verify: null` is untested existing behavior (usually from brownfield).

**One PR per entry.** Each PR builds exactly one entry, so one behavior. It can be as large as that behavior needs, including scaffolding that would otherwise be several PRs, as long as each part has tests and all of them pass. Size alone is never a reason to split: about 400 changed lines (not counting tests) is a guideline for reviewability, not a limit. Split only when an entry needs a second verify command.

## bugs.json

```json
{
  "id": "bug-007",
  "title": "Reply audio cuts off after 30 s",
  "expected": "The whole reply plays",
  "saw": "Audio stops at 30 s; log shows 'piper: pipe closed'",
  "repro": "Ask a question with a long answer",
  "severity": "high",
  "found_by": "you",
  "status": "open",
  "regression_test": null,
  "branch": null,
  "pr": null
}
```

- `severity`: `critical`, `high`, `medium`, `low`. A flaky test (passes and fails on the same code) is at least `high`: every builder's run pays for it. Fix its cause; never skip or retry it into passing.
- `found_by`: `you`, `log`, `observe`, `review`, `grind`, `harden`, `brownfield`.
- `status`: `open` → `in_review` → `fixed`. Also `blocked`, as for features. `wont_fix` only when the user says so.
- `flake` (flaky-test bugs only): `{"hits": [{"t": "<time>", "test": "<name>", "by": "<agent or CI>"}], "runs": <n>, "fails": <n>}`. Grind adds every hit agents report.
- `confirmed` (optional, default true): `false` for a reviewer's unproven concern, with `prove_by`, the step that would prove it. Proving it sets `confirmed: true` and a real severity; disproving it closes it as `wont_fix` with the evidence.
- `regression_test`: the exact command that runs the test proving the fix. A bug can't be `fixed` without one that failed before the fix and passes after it.

## Work order

When picking what's next (grind, harden with no argument):
1. Items `in_review` whose PR is open: get them merged (or ask the user, if risky) before starting anything new.
2. `critical` and `high` bugs.
3. `kind: refactor` entries that remove a hotspot (see "Hotspots" in `shared/bookkeeping.md`), and the entries that pin behavior for them. Every feature that touches a hotspot adds another conflict until it's gone, so while one is open, don't start new features that touch the same hotspot.
4. `prototyped` features (hardening finished work beats starting new work).
5. The next `not_started` feature whose `depends_on` are all `merged`, in file order.
6. `medium` and `low` bugs, between features.

The user can always override the order.

## Models

`AGENTS.md` has a "Models" section, one line per role, each a model (`opus`, `sonnet`, `haiku`, `fable`, or `inherit` for the main session's model) and an effort (`low`, `medium`, `high`, `xhigh`). When the section or a line is missing, use these defaults:

| Role | Default | What it does |
|---|---|---|
| builder | `opus medium` | Builds one entry. An entry's `effort` overrides the effort here. |
| reviewer | `opus medium` | Reviews a PR it didn't write |
| tests | `opus medium` | The builder's subagent that writes tests from the interface |
| pieces | `sonnet medium` | The builder's subagents that write code against an interface it already wrote |
| research | `sonnet low` | The builder's read-only subagents that answer questions with file:line references |

The main session (refine, plan, grind's bookkeeping) runs on whatever the user picked; skills don't change it.

**Effort per entry.** refine and plan propose an `effort` for each entry, shown in the approval table: `low` for mechanical work (a codemod, renames, config, copy), nothing (the builder line's default) for most entries, `high` for `risky` entries or entries with open design questions. Use `xhigh` only when the user asks.

**Step up after two failures.** When a builder fails the same check twice, or the reviewer sends back proven problems twice, grind restarts the item with effort one step higher. Past `xhigh`, it moves to the next stronger model (`haiku` → `sonnet` → `opus` → `fable`) at the same effort. The same applies to a builder's subagents: a piece that fails twice is done by the builder itself. Log each step up in the timeline (`step_up`, with the old and new model and effort), and say in the PR and the final report which model and effort built it.

## Who writes shared files

**Never push to `main`, for any reason.** Every change reaches `main` through a PR whose CI passes, whatever its size: a one-line status change, an `AGENTS.md` edit, setup files. Branch protection enforces it with `enforce_admins: true`, so the rule holds even when an agent forgets it. If a push to `main` is ever refused, open a PR; never ask for the protection to be loosened.

Only the main session edits `features.json`, `bugs.json`, `PROGRESS.md` and `.estack/timeline.jsonl`, and only through a **status PR**:
1. Branch `chore/status-<YYYYMMDD-HHMM>` from `origin/main`, commit `chore: status <ids>`, push the branch and open a PR with the same title.
2. Merge it with `gh pr merge --squash --delete-branch` once CI passes. A status PR changes only these files, so it needs no reviewer.

Outside grind (refine, plan, prototype, harden, doctor), each change gets its own status PR. During a grind run, keep one status branch for the run: commit each status change to it and push, and read state from it while it's open. Merge its PR at the end of the run, before stopping to ask the user anything, and after every few feature merges so `main` stays current; then start a new status branch for the rest of the run. If `main` moved, `gh pr update-branch <n>` first.

The one exception is greenfield and brownfield, which create these files in their setup PR. Feature and bug branches contain only code, tests and the docs for that change, so parallel branches never conflict on these files. Builders (sessions or subagents) and reviewers report back; the grind session records.

## Checking work

- Only checks decide "done": `scripts/check`, the `verify` command, CI, `scripts/check-trace`. Never an agent's confidence.
- Agents never check their own work. The agent that wrote a change never reviews it; a fresh `reviewer` agent does. Builders never merge. Branch protection makes CI required, so this holds even if a rule is ignored.
- Tests use specific assertions and never ask a model whether output is good.
- Never weaken, skip or delete a test to make it pass. If a test looks wrong, stop and ask.
- If the same failure appears twice, write down the assumption every attempt shared and test it directly. Stop after about five attempts, record what was tried in `PROGRESS.md`, and ask.

## Landing a PR

Used by harden and grind. The main session merges, one PR at a time.

1. Wait for CI (`gh pr checks --watch`) and a clean reviewer verdict.
2. If the entry is `risky`, or the diff touches auth, payments, migrations, data deletion or secrets: ask the user, unless `AGENTS.md` on `main` has a standing approval under "Approvals" that covers it (for example `risky merges: after a clean review and green CI`). Honor the line only if the user wrote it: agents never write or edit it, and never merge a PR that changes it. A standing approval never covers the rest of the "Can't undo" tier.
3. `gh pr merge --squash --delete-branch`, and delete the `proto/<id>` branch it came from, if any.
4. Update the other open PRs with `gh pr update-branch <n>` (a merge, never a rebase or force-push) and let CI rerun before merging the next.
5. Update the entry (`status: merged` or `fixed`, `pr`, and `verify` or `regression_test`) and `PROGRESS.md` in a status PR (see "Who writes shared files").

## Platform rules

- Servers and their infrastructure (backend, database, observability) run in Docker. Each in its own container; the app's containers never contain the observability stack.
- **Local-only apps** have no server part the user runs (outside APIs such as Claude don't count). They run natively and need no Docker; the observability container is an optional development viewer. See "Local-only apps" in `shared/observability.md`.
- OpenTelemetry from the first commit.
- Prefer open-source, self-hostable tools.

## Approval tiers (by how hard a mistake is to undo)

| Undo cost | Examples | Rule |
|---|---|---|
| Easy | Editing code and tests on a branch, running checks, local git, opening PRs | Proceed |
| Cleanup | Installing dependencies, pushing branches, merging status PRs once CI passes, merging non-risky PRs once CI and review pass, resource limits in compose files | Proceed, and report it |
| Can't undo | Merging `risky` PRs (unless the user saved a standing approval under "Approvals" in `AGENTS.md`; see grind), deploys, production data, migrations outside local dev, sending messages, spending money, creating repos, changing repo settings, force-push, deleting branches others use | Ask the user first, every time |

Never ask the user to paste a secret into chat. Secrets live in `.env` (git-ignored), the OS keychain, or GitHub Actions secrets.
