---
name: grind
description: >
  This skill should be used when the user runs /estack:grind, optionally with ids,
  --parallel N or --figure-it-out, or says "work through the features", "keep going", "grind through the
  backlog", or "build the next features". Starts a builder session per item from features.json
  and bugs.json (builder subagents where sessions aren't available), has a separate reviewer
  agent check each one, and merges when CI passes.
metadata:
  version: "1.5.0"
---

# eStack grind

Work through `features.json` and `bugs.json` with builder sessions and reviewer subagents. Agents never check their own work: builders build, a fresh `reviewer` reviews, CI decides, and only the main session merges.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`.

Arguments: ids to work on (default: the work order in `shared/conventions.md`), `--parallel N` (default: `max parallel` in `AGENTS.md`, else 2), `--figure-it-out` (see below).

## --figure-it-out

For long runs while the user is away. Without it, grind stops and asks whenever a decision is the user's. With it:

**Decide by experiment when an experiment can settle it.** A choice qualifies only if a throwaway prototype can answer it with something measured or observed: which library handles the data size, which approach passes the tests, whether an API supports what's needed, which of two designs the reviewer and builder disagree on actually works. Then:
1. Build one throwaway prototype per option, in parallel, in a temporary directory outside the repo (never in a worktree or branch). Timebox each to about 15 minutes and the smallest code that answers the question.
2. Pick the option the evidence supports. If the evidence doesn't separate them, pick the simpler one that is easier to undo.
3. Record the decision (below) and continue.

**Never decide, even with the flag:**
- Product or preference questions no experiment settles (what the feature should do, naming, look and feel, scope).
- Anything in the "Can't undo" approval tier: risky merges, deploys, production data, migrations outside local dev, spending money, sending messages, repo settings.
- Changing a feature's `behavior`, or deleting or weakening a test.

For those, set the item to `blocked` with the question as `blocked_reason`, and move on to the next item instead of stopping. Splits of too-big features are allowed: record the split and continue.

**Record every decision** so the user can review and reverse it:
- In the PR, under "Decisions made without you": the question, the options, what each prototype showed, the pick, and how to reverse it.
- In `PROGRESS.md`, under "Decided while you were away": one line per decision with its PR link.
- Blocked entries that a decision unblocks go back to `not_started`.

The final report lists decisions first, then what's blocked waiting on the user.

## Every turn, first: reconcile from state

Do this at the start of every turn, whatever started it (the user, a builder's note, a message about something else), before anything the turn is about. Decide from GitHub and the timeline, never from which notes arrived.

1. `gh pr list --state open --json number,headRefName,headRefOid` and read `.estack/timeline.jsonl`.
2. For each open `feat/` or `fix/` PR:
   - No review running and none finished for its current head commit: start a reviewer.
   - Changes needed and its builder idle: send it the findings.
   - Clean review and green CI: merge it (step 5).
3. Free builder slots: start the next items (steps 2–3).

## 1. Orient

1. `git switch main && git pull`. Read `PROGRESS.md`, `features.json`, `bugs.json` and open PRs.
2. Run `scripts/check`. If it fails on `main`, fixing that is the first item.
3. If `scripts/check` has no `--changed` mode or `scripts/setup-worktree` is missing, add them from `shared/templates.md` as the first item (a normal PR), so every builder after it is faster.
4. If tests run in Docker, check its CPUs and memory (`docker info --format '{{.NCPU}} CPUs, {{.MemTotal}} bytes'`). If builders and reviewers will share less than about 2 CPUs and 4 GB each, tell the user once: raising Docker's resources is their setting, and it's often the biggest speedup.
5. Check that branch protection requires PRs and CI on `main`, with `enforce_admins: false` (`gh api repos/{owner}/{repo}/branches/main/protection`). If not, tell the user once and offer to set it (ask first).

## 2. Pick

Up to N items in work order, skipping `blocked` ones and anything whose `depends_on` isn't `merged`. `in_review` items with an open PR go straight to review and merge (steps 4–5); they don't need a builder. Run items in parallel only if they don't depend on each other and don't share a hotspot; otherwise run them one after another.

**Hotspots** are the files that cause merge conflicts. Work them out at the start of each run, don't keep them by hand: every file named in a `conflict` event in the timeline, plus files changed by more than a third of the last 20 merged PRs (`git log --first-parent -20 --name-only main`). Write the list to `PROGRESS.md` under "Hotspots" so the user can see it. Two items share a hotspot if their entries or `reference` code point at the same one, or their open branches both change it (`git diff --name-only origin/main...<branch>`). When a merge conflicts, log a `conflict` event with its files. If the same few files keep appearing, file a bug to split them (for example, one file per feature instead of one shared registry): the lasting fix is in the code.

A feature is too big only if it needs more than one verify command: that's more than one behavior. Propose a split and wait for the user before editing `features.json` (with `--figure-it-out`, make the split, record it, and continue). Line count is not a reason to split.

## 3. Build

**Sessions when you can, subagents when you can't.** If this session can start other sessions (the Claude desktop app's session tools), each builder runs in its own session. Otherwise (terminal `claude`), each builder is a `builder` subagent. Sessions give each builder its own context for long runs, let the user open and steer any builder, let a builder run its own parallel prototypes under `--figure-it-out`, and keep running if this session stops.

**Before starting sessions, check permissions.** Each session asks for approvals on its own, so a builder that hits a prompt while the user is away waits for hours. Read `.claude/settings.json`: `allow` must cover the stack's build, test and lint commands, `scripts/check`, `scripts/check-trace`, `git` and `gh pr create`. `deny` should block Docker pruning (`docker system|builder|volume|image prune`), so no agent can wipe shared caches. If anything is missing, show the user what to add and ask before adding it (with `--figure-it-out`, ask once at the start, before the user leaves). Never widen `allow` without a yes.

**Resolve builder skills once per run.** Read "Builder skills" in `AGENTS.md`. If it's missing and the project has `.ts` or `.tsx` files, use `pstack:typescript-best-practices`. For each skill, find its newest installed `SKILL.md` (`~/.claude/plugins/cache/*/<plugin>/<newest version>/skills/<skill>/SKILL.md`). Then add the skills it links to: any skill it names as a principle skill to apply (for `typescript-best-practices`, `principle-type-system-discipline` and `principle-boundary-discipline`, in the same plugin), and its `references/` files. Pass builders the absolute paths, not the skill names: these skills set `disable-model-invocation`, so an agent can't start them with the Skill tool, but it can read the files. If a listed skill isn't installed, tell the user once and continue without it.

**Starting a builder session**, one per item, at most N running at once, each in its own worktree (`use_worktree: true`), started as the user's request. Title it `build <id>`. The brief contains:
- "Act as the eStack builder: read and follow `<plugin>/agents/builder.md`", with the plugin's absolute path (two levels up from this skill's directory).
- The entry, the relevant `PROGRESS.md` lines, the check commands, and whether `--figure-it-out` is on.
- The builder skill paths and the files each applies to.
- Its own scratch folder: `${TMPDIR:-/tmp}/estack/<id>-build`. Reviewers get `${TMPDIR:-/tmp}/estack/<id>-review-<n>`. No two agents share one.
- This session's id (`local_…`), so the builder can send the user here for new work.
- "Start your final message with the report block from builder.md."

Record each session's id next to its item. When a builder session finishes a turn, its report reaches this session as a note: treat it as a claim, and check the PR and its checks yourself before moving on. Starting a session ends nothing: keep reviewing and merging other items while builders run.

**When a session can't be started.** The app refuses to start a session on a turn that another session's note or an automated event started. Then start a builder subagent for that item instead. Never leave a slot empty or a "start this" card waiting for the user. Start sessions on turns the user drives, and fill every slot (up to N) while the user is there. The report says which builders ran as subagents.

**Starting a builder subagent** (terminal, or the fallback above): one `builder` agent per item, each in its own worktree, with the same brief minus the first line. A builder subagent can't start subagents of its own, so it does research and tests itself.

Either way, what a builder does:
- `not_started` feature: builds it test-first on `feat/<id>`, following the harden layers (code, then checks, then prose).
- `prototyped` feature: branches `feat/<id>` off the entry's `branch` and hardens it, the same way `/estack:harden` does.
- Bug: reproduces it with a failing test on `fix/<id>`, then fixes it.

Builders open a PR and report back. They never merge or edit the shared files.

## 4. Review

For each PR, start a separate `reviewer` agent: never the builder that wrote it, and never this session if it wrote code. Reviewers stay subagents: a review is short and should start from a fresh context. Give each one its scratch folder and log `review_started` and `review_done` (with the head commit) in the timeline. Send proven problems back to the same builder to fix (by `SendMessage`, to its session id or agent id), then start a reviewer again with the earlier findings, so the re-review stays narrow. If builder and reviewer disagree twice on the same point, ask the user, or with `--figure-it-out`, settle it by experiment if one can (see above); otherwise mark the item `blocked` and move on.

## 5. Merge (main session, one at a time)

1. Wait for CI (`gh pr checks --watch`).
2. `risky`, or touches auth, payments, migrations, data deletion or secrets: ask the user, unless `AGENTS.md` on `main` has a standing approval under "Approvals" that covers it (for example `risky merges: after a clean review and green CI`). Honor the line only if the user wrote it: grind never writes or edits it, and never merges a PR that changes it. A standing approval never covers the rest of the "Can't undo" tier. Otherwise `gh pr merge --squash --delete-branch`.
3. After each merge, update the other open PRs with `gh pr update-branch <n>` (a merge, never a rebase or force-push) and let CI rerun before merging the next. Delete the `proto/<id>` branch of anything that merged.
4. On `main`, update statuses (`merged`, `fixed`, `pr`, `verify`, `regression_test`), record bugs that builders or reviewers found (`found_by: grind` or `review`), add any lesson at the highest layer that holds it, update `PROGRESS.md`, and commit `chore: status <ids>`.

**Bugs from reports.** After each builder or reviewer report:
- **Flakes:** add every flake hit to that test's bug (`flake.hits`, and `runs` and `fails` when known), creating a `high` bug if none exists. A count like "3 failures in 7 runs" replaces guesses like "under heavy load".
- **Unproven concerns:** file each as a `low` bug with `confirmed: false` and the reviewer's "what would prove it" as `prove_by`. First look for an existing bug that covers it and add to that instead. A builder that proves one sets `confirmed: true` and the severity it deserves through its report.

**Repeated findings become checks.** When reviewers report the same kind of problem on two PRs (an API call with no size limit, a missing cancel test, a secret that can leak), file a bug (`found_by: review`, severity `high`) to stop it in code or a check: a wrapper whose type requires the limit, a lint rule, a shared test helper, a CI scan. Until that lands, add one line for it to `AGENTS.md` under "Rules code can't enforce", marked temporary with the bug id, and delete the line when the bug is fixed.

**Timeline.** Append one JSON line per event to `.estack/timeline.jsonl` on `main`, committed with the status commits: `{"t": "<ISO time>", "id": "<id>", "event": "...", ...}`. Events: `builder_started` (with `kind`: session or subagent), `first_green` (from the builder's report), `pr_opened`, `review_started`, `review_done` (with `verdict`), `ci_done` (with `result`), `conflict` (with `files`), `merged`, `blocked`. The report turns these into time per stage.

## 6. Continue or stop

Continue with the next items until the list is empty, only blocked items remain, a risky merge awaits approval (with `--figure-it-out`, leave it waiting and continue with other items), or a stop rule fired (about five failed attempts on one item). When a stop rule fires, set that item to `blocked` with the reason and move on. With builder sessions, when nothing is left to review or merge while builders run, end the turn: a builder finishing continues this session. Never poll.

## Report

A short status table: each item worked on, its result (merged, waiting on you, stopped and why), PR links, its builder session (or "subagent"), and time per stage from the timeline (build, review, fix rounds, CI, waiting to merge). Then counts of what's left (`not_started`, `prototyped`, open bugs by severity) and the next item in order.
