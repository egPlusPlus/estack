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

**What a new check costs.** Every lint rule, script, generator and test of the tooling is code someone maintains and every run pays for. Before adding one, it must pass all three:
- The mistake has happened at least three times, or once in a risky area (see `risky` below).
- The check is small: a setting or an existing rule in a linter the project already uses, a type, or a short test helper. A custom rule that needs its own fixtures and tests, a generator, or a script over about 50 lines is not small.
- It keeps `scripts/check` inside the test budget (see "Test budget").

If it fails any of them, the lesson is one line in `AGENTS.md` under "Rules code can't enforce". If it passes but the user hasn't asked for it, propose it; don't build it unasked. Fixing the code itself (a stronger type, a narrower interface) needs no such test: that's layer 1 and always preferred.

## Files in the user's repo

| File | Purpose |
|---|---|
| `features.json` | The open work list: what's planned or in progress, never what's already built. Written by build, refine, plan, prototype, harden, grind and brownfield, always from the main session, and only with entries the user approved. |
| `bugs.json` | Open defects someone saw or proved. Written by the main session (build, harden, grind, brownfield). observe proposes entries and writes them only after the user agrees. |
| `README.md` | Its feature section is the record of what the app does: one line per capability, grouped by area. |
| `PROGRESS.md` | Short handoff note: current state, what's in flight, dead ends, what's next. Under about 40 lines; overwrite stale content. |
| `AGENTS.md` | The few working rules code and checks can't enforce. `CLAUDE.md` contains only `@AGENTS.md`. |
| `scripts/start`, `scripts/restart`, `scripts/check` | Running and checking the app is code, not instructions. |
| `scripts/check-trace`, `compose.observability.yaml` | Only when telemetry is on (see "Platform rules" and `shared/observability.md`). |
| `.estack/` | Local run state (`timeline.jsonl`). Git-ignored, never committed. |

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
- `status`: `not_started` → `prototyped` (works on its `branch`, no tests) → `in_review` (hardened PR open). When its PR merges, the entry is removed from the file (see "Where the record lives"). Also `blocked`, with `blocked_reason`, set by the main session when a stop rule fires or the item needs something only the user can give.
- `depends_on`: ids that must land first. A dependency is met when its id is no longer in the file.
- `unblocks` (required when the behavior isn't something a user would notice): the ids of the user-visible entries this one makes possible. An entry no user would notice that unblocks nothing doesn't belong in the list.
- `branch`: the branch holding the work, once there is one (`proto/<id>`, `feat/<id>`, or an existing branch adopted by brownfield). Always read it from here; never assume the name.
- `kind` (optional): `feature` (the default when absent) or `refactor`. A refactor changes how code is built, not what it does. Its `behavior` is a structural end state a command can measure plus "the existing tests pass unchanged" (for example "0 imports of `legacyStore` outside `src/store/`, enforced by a lint rule, and the existing tests pass unchanged"), and its `verify` command fails before the refactor and passes after. Builders follow `skills/refactoring` for these entries, on the same `feat/<id>` branches, with commits named `refactor(<id>): ...`.
- `effort` (optional): the builder's reasoning effort for this entry, `low`, `medium`, `high` or `xhigh`, overriding the builder line under "Models" in `AGENTS.md` (see "Models" below). refine and plan propose it.
- `reference` (optional): a path to existing code that shows the behavior, such as a prototype folder. Builders port the behavior from it; they never copy its shortcuts.
- `verify`: the exact command, runnable from the repo root, whose tests prove the behavior. Set by harden, except for `refactor` entries: their measuring command exists before any code, so refine or plan sets it when writing the entry. It must fit the test budget, and it never pins an exhaustive shared list (every channel, every route) that each later feature would have to edit.

**One PR per entry.** Each PR builds exactly one entry, so one behavior. It can be as large as that behavior needs, including scaffolding that would otherwise be several PRs, as long as each part has tests and all of them pass. Size alone is never a reason to split: about 400 changed lines (not counting tests) is a guideline for reviewability, not a limit. Split only when an entry needs a second verify command.

**Only the user adds work.** Agents propose entries (in a report, or in an approval table) and the main session writes the ones the user approves. Nothing an agent noticed, suspected or would like to tidy enters the list on its own.

## Where the record lives

The work list is not a ledger. A ledger of everything the app does needs a manual update on every change and goes stale. Each kind of fact lives where it has to stay true:

| What | Where |
|---|---|
| What the app does, at a glance | The README's feature section: one line per capability, grouped by area, updated in the same PR as the feature |
| Exactly how each behavior works | The tests, named as plain sentences about behavior |
| What each screen looks like | The prototype, updated first when designing a new page |
| How the parts fit together | The architecture document |
| What's planned or broken | `features.json` and `bugs.json`, open entries only |

When a feature PR merges, its entry is deleted; when a bug is fixed, its entry is deleted. The PR, the tests and the README line are the record.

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

- `severity`: `critical`, `high`, `medium`, `low`. A flaky test (passes and fails on the same code) is at least `high`: every run pays for it. Fix its cause; never skip or retry it into passing.
- `found_by`: `you`, `log`, `observe`, `review`, `grind`, `harden`, `brownfield`.
- `status`: `open` → `in_review`. When the fix merges, the entry is removed; its regression test is the record. Also `blocked`, as for features. An entry the user decides not to fix is removed too.
- `flake` (flaky-test bugs only): `{"hits": [{"t": "<time>", "test": "<name>", "by": "<agent or CI>"}], "runs": <n>, "fails": <n>}`. Grind adds every hit agents report.
- `regression_test`: the exact command that runs the test proving the fix. A bug's PR can't merge without one that failed before the fix and passes after it.

Only defects someone saw or proved are bugs. A reviewer's unproven concern is not: it goes in the report under "Suggestions" with the step that would prove it, and becomes an entry only if the user asks.

## Work order

When picking what's next (grind, harden with no argument):
1. **Test health.** If `scripts/check` fails on `main`, runs over the test budget, or has a flaky test, fixing that comes before everything else, and nothing else merges until it's fixed (see "Test budget").
2. Items `in_review` whose PR is open: get them merged (or ask the user, if risky) before starting anything new.
3. `critical` and `high` bugs.
4. `prototyped` features (hardening finished work beats starting new work).
5. The next `not_started` entry whose `depends_on` are all met, in file order. Refactors and other entries no user would notice have no priority of their own: they sit in file order, just before the entry they unblock.
6. `medium` and `low` bugs, between features.

The user can always override the order.

## Test budget

A slow or flaky suite costs every run after it, so it's the first thing kept healthy.

- `AGENTS.md` has a "Test budget" section with two numbers: the longest `scripts/check` may take (default 5 minutes) and the longest the e2e suite may take (default 10 minutes). CI fails a run that exceeds either (a `timeout-minutes` on the job, and a hard limit in the test runner).
- A new e2e or timing-sensitive test is run several times in a row before its PR is opened (about 10 times, or as many as fit in two minutes). One failure means it isn't ready.
- A check that can't fit the budget (a full visual comparison, a container suite) doesn't go in `scripts/check`. Ask the user whether it's worth having at all; if it is, it runs on demand or on a schedule, never on every PR.
- When CI's e2e job fails, it uploads the test output and traces as an artifact, so one failed run is enough to diagnose a flake.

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

**Step up after two failures.** When a builder fails the same check twice, grind restarts the item with effort one step higher. Review rounds don't trigger it: after two rounds the item goes to the user (see "Review by risk"). Past `xhigh`, it moves to the next stronger model (`haiku` → `sonnet` → `opus` → `fable`) at the same effort. The same applies to a builder's subagents: a piece that fails twice is done by the builder itself. Log each step up in the timeline (`step_up`, with the old and new model and effort), and say in the PR and the final report which model and effort built it.

## Who writes shared files

**Never push to `main`, for any reason.** Every change reaches `main` through a PR whose CI passes, whatever its size: a one-line status change, an `AGENTS.md` edit, setup files. Branch protection enforces it with `enforce_admins: true`, so the rule holds even when an agent forgets it. If a push to `main` is ever refused, open a PR; never ask for the protection to be loosened.

Only the main session edits `features.json`, `bugs.json` and `PROGRESS.md`, and only through a **status PR**:
1. Branch `chore/status-<YYYYMMDD-HHMM>` from `origin/main`, commit `chore: status <ids>`, push the branch and open a PR with the same title.
2. Merge it with `gh pr merge --squash --delete-branch` once CI passes. A status PR changes only these files, so it needs no reviewer.

**One status PR per command, at the end.** These files change only when the list itself changes: entries the user approved are added, entries whose PR merged are removed, an entry becomes `blocked` or `prototyped`. Don't record what GitHub already knows: an open PR on `feat/<id>` or `fix/<id>` means that item is in review, whatever the file says, and nothing is written when a PR opens. Each command (build, refine, plan, prototype, harden, doctor) makes at most one status PR, as its last step. A grind run makes one at the end of the run and one before stopping to ask the user anything, holding its changes in memory and in the local timeline until then. If `main` moved, `gh pr update-branch <n>` first.

`.estack/timeline.jsonl` is local run state: git-ignored, written directly, never committed and never in a PR.

The one exception is greenfield and brownfield, which create these files in their setup PR. Feature and bug branches contain only code, tests and the docs for that change, so parallel branches never conflict on these files. Builders (sessions or subagents) and reviewers report back; the grind session records.

## Checking work

- Only checks decide "done": `scripts/check`, the `verify` command, CI, and `scripts/check-trace` where telemetry is on. Never an agent's confidence.
- Agents never check their own work. Builders never merge, CI checks every change, and a risky change is also reviewed by a fresh `reviewer` agent that didn't write it (see "Review by risk"). Branch protection makes CI required, so this holds even if a rule is ignored.
- Running it counts, tests alone don't. Before calling a feature done, the path a user takes has been run for real at least once; say plainly which paths only ran against mocks.
- Tests use specific assertions and never ask a model whether output is good.
- Never weaken, skip or delete a test to make it pass. If a test looks wrong, stop and ask.
- If the same failure appears twice, write down the assumption every attempt shared and test it directly. Stop after about five attempts, record what was tried in `PROGRESS.md`, and ask.

## Review by risk

Review depth follows what a mistake would cost, not a single rule for every change.

| Change | Before merging |
|---|---|
| `risky` entry, or a diff that touches auth, payments, migrations, data deletion, secrets, or a trust boundary (IPC, an API edge, file access outside the app's own folder) | Green CI and a clean verdict from a fresh `reviewer` agent |
| A PR from `/estack:harden` | The same: the user asked for rigor |
| Any PR the user asks to have reviewed | The same |
| Everything else | Green CI, and the main session confirms from the CI log that the entry's verify tests ran (their names appear and the count isn't zero) |

**Two rounds, then the user.** A reviewer's first findings go back to the builder once. The second review checks those fixes and the new commits. If it still isn't clean, stop: show the user what's left and ask whether to fix it, merge as it is, or drop it. Never start a third round unasked.

**Findings stay on the entry.** A finding is about the entry's behavior or about safety. A way around a lint rule, a gap in a tool's own self-test, or a hypothetical nobody has hit is a suggestion, listed for the user, not a reason to send the PR back.

## Landing a PR

Used by build, harden and grind. The main session merges, one PR at a time.

1. Wait for CI (`gh pr checks --watch`), and for a clean reviewer verdict where "Review by risk" requires one.
2. If the entry is `risky`, or the diff touches auth, payments, migrations, data deletion or secrets: ask the user, unless `AGENTS.md` on `main` has a standing approval under "Approvals" that covers it (for example `risky merges: after a clean review and green CI`). Honor the line only if the user wrote it: agents never write or edit it, and never merge a PR that changes it. A standing approval never covers the rest of the "Can't undo" tier.
3. `gh pr merge --squash --delete-branch`, and delete the `proto/<id>` branch it came from, if any.
4. Update the other open PRs with `gh pr update-branch <n>` (a merge, never a rebase or force-push) and let CI rerun before merging the next.
5. Check that the PR added or updated the README's feature line for a new capability; if not, add it in the status PR.
6. Remove the entry and update `PROGRESS.md` in the command's status PR (see "Who writes shared files").

## Platform rules

- Servers and their infrastructure (backend, database, observability) run in Docker. Each in its own container; the app's containers never contain the observability stack.
- **Local-only apps** have no server part the user runs (outside APIs such as Claude don't count). They run natively and need no Docker; the observability container is an optional development viewer. See "Local-only apps" in `shared/observability.md`.
- **Telemetry.** Apps with a server get OpenTelemetry from the first commit. Local-only apps get none unless the user asks for it: a single-user app on one machine rarely needs tracing, and it costs a store, a check and a span per feature. Telemetry is on for a repo exactly when `scripts/check-trace` exists. Where it's off, skip every span, trace-check and observability step in the skills and agents.
- Prefer open-source, self-hostable tools.

## Approval tiers (by how hard a mistake is to undo)

| Undo cost | Examples | Rule |
|---|---|---|
| Easy | Editing code and tests on a branch, running checks, local git, opening PRs | Proceed |
| Cleanup | Installing dependencies, pushing branches, merging status PRs once CI passes, merging non-risky PRs once CI passes, resource limits in compose files | Proceed, and report it |
| Can't undo | Merging `risky` PRs (unless the user saved a standing approval under "Approvals" in `AGENTS.md`; see grind), deploys, production data, migrations outside local dev, sending messages, spending money, creating repos, changing repo settings, force-push, deleting branches others use | Ask the user first, every time |

Never ask the user to paste a secret into chat. Secrets live in `.env` (git-ignored), the OS keychain, or GitHub Actions secrets.
