---
name: grind
description: >
  This skill should be used when the user runs /estack:grind, optionally with ids,
  --parallel N or --figure-it-out, or says "work through the features", "keep going", "grind through the
  backlog", or "build the next features". Starts a builder session per item from features.json
  and bugs.json (builder subagents where sessions aren't available), has a separate reviewer
  agent check each one, and merges when CI passes.
metadata:
  version: "2.1.0"
---

# eStack grind

Work through `features.json` and `bugs.json` with builder sessions and reviewer subagents. Agents never check their own work: builders build, a fresh `reviewer` reviews, CI decides, and only the main session merges.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`, and `shared/bookkeeping.md` before the first merge of the run.

Arguments: ids to work on (default: the work order in `shared/conventions.md`), `--parallel N` (default: `max parallel` in `AGENTS.md`, else 2), `--figure-it-out` (see below).

## --figure-it-out

Lets agents settle choices an experiment can answer, so a run keeps going while the user is away. When the flag is on, read `shared/decisions.md` and pass it on to builders. Splits of too-big features are allowed under it: make the split, record it, and continue.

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
3. Run the checks in `/estack:doctor` (read the plugin's `skills/doctor/SKILL.md`, one level up from this skill's directory). A blocker stops the run. A missing `--changed` mode or `scripts/setup-worktree` becomes the first item (a normal PR), so every builder after it is faster. Tell the user about everything else once and ask before fixing it (with `--figure-it-out`, ask all of it at the start, before the user leaves). Never widen `allow` in `.claude/settings.json` without a yes.

## 2. Pick

Up to N items in work order, skipping `blocked` ones and anything whose `depends_on` isn't `merged`. `in_review` items with an open PR go straight to review and merge (steps 4–5); they don't need a builder. Run items in parallel only if they don't depend on each other and don't share a hotspot; otherwise run them one after another.

Work out the hotspots at the start of each run, as `shared/bookkeeping.md` describes.

A feature is too big only if it needs more than one verify command: that's more than one behavior. Propose a split and wait for the user before editing `features.json` (with `--figure-it-out`, make the split, record it, and continue). Line count is not a reason to split.

## 3. Build

**Sessions when you can, subagents when you can't.** If this session can start other sessions (the Claude desktop app's session tools), each builder runs in its own session. Otherwise (terminal `claude`), each builder is a `builder` subagent. Sessions give each builder its own context for long runs, let the user open and steer any builder, let a builder run its own parallel prototypes under `--figure-it-out`, and keep running if this session stops.

**Resolve builder skills once per run.** Read "Builder skills" in `AGENTS.md`. If it's missing or empty, builders get no skill files. For an `estack:` skill, use `skills/<skill>/` in this plugin (one level up from this skill's directory). For another plugin's skill, find its newest installed copy (`~/.claude/plugins/cache/*/<plugin>/<newest version>/skills/<skill>/`). Either way, pass builders the absolute paths of its `SKILL.md`, its `references/` files, and any file it tells the reader to apply first, not the skill names: these skills set `disable-model-invocation`, so an agent can't start them with the Skill tool, but it can read the files. If a listed skill isn't installed, tell the user once and continue without it.

**Resolve models once per run.** Read "Models" in `AGENTS.md`, filling missing lines from the defaults in "Models" in `shared/conventions.md`. Each builder runs on the builder line's model, at the entry's `effort` if it has one, otherwise the builder line's effort. Each reviewer runs on the reviewer line. Step up after two failures as that section says.

**Starting a builder session**, one per item, at most N running at once, each in its own worktree (`use_worktree: true`), started as the user's request, with the builder's model and effort (if starting a session can't set effort, set it on the new session right after). Title it `build <id>`. The brief contains:
- "Act as the eStack builder: read and follow `<plugin>/agents/builder.md`", with the plugin's absolute path (two levels up from this skill's directory).
- The entry, the relevant `PROGRESS.md` lines, the check commands, and whether `--figure-it-out` is on.
- Its model and effort, and the tests, pieces and research lines, for the subagents it starts.
- The builder skill paths and the files each applies to. For a `"kind": "refactor"` entry, add this plugin's `skills/refactoring/SKILL.md` and its `references/` (one level up from this skill's directory), applying to the whole change.
- Its own scratch folder: `${TMPDIR:-/tmp}/estack/<id>-build`. Reviewers get `${TMPDIR:-/tmp}/estack/<id>-review-<n>`. No two agents share one.
- This session's id (`local_…`), so the builder can send the user here for new work.
- "Start your final message with the report block from builder.md."

Record each session's id next to its item. When a builder session finishes a turn, its report reaches this session as a note: treat it as a claim, and check the PR and its checks yourself before moving on. Starting a session ends nothing: keep reviewing and merging other items while builders run.

**When a session can't be started.** The app refuses to start a session on a turn that another session's note or an automated event started. Then start a builder subagent for that item instead. Never leave a slot empty or a "start this" card waiting for the user. Start sessions on turns the user drives, and fill every slot (up to N) while the user is there. The report says which builders ran as subagents.

**Starting a builder subagent** (terminal, or the fallback above): one `builder` agent per item, each in its own worktree, with the builder's model and effort, the same brief minus the first line, plus the plugin's absolute path (so it can read `shared/`). A builder subagent can't start subagents of its own, so it does research and tests itself.

Either way, what a builder does:
- `not_started` feature: builds it test-first on `feat/<id>`, following the harden layers (code, then checks, then prose).
- `prototyped` feature: branches `feat/<id>` off the entry's `branch` and hardens it, the same way `/estack:harden` does.
- Bug: reproduces it with a failing test on `fix/<id>`, then fixes it.
- Refactor: on `feat/<id>`, takes the code to the entry's measured end state without changing behavior, following `skills/refactoring`.

Builders open a PR and report back. They never merge or edit the shared files.

## 4. Review

For each PR, start a separate `reviewer` agent on the reviewer line's model and effort, with the PR number, the entry and its scratch folder: never the builder that wrote it, and never this session if it wrote code. Reviewers stay subagents: a review is short and should start from a fresh context. Give each one its scratch folder and log `review_started` and `review_done` in the timeline. Send proven problems back to the same builder to fix (by `SendMessage`, to its session id or agent id), then start a reviewer again with the earlier findings, so the re-review stays narrow. If builder and reviewer disagree twice on the same point, ask the user, or with `--figure-it-out`, settle it by experiment if one can (see above); otherwise mark the item `blocked` and move on.

## 5. Merge (main session, one at a time)

Follow "Landing a PR" in `shared/conventions.md`. Then, and after each builder or reviewer report, update the record as `shared/bookkeeping.md` describes: flakes, unproven concerns, repeated findings, lessons at the highest layer that holds them, and timeline events. Record bugs that builders or reviewers found (`found_by: grind` or `review`).

## 6. Continue or stop

Continue with the next items until the list is empty, only blocked items remain, a risky merge awaits approval (with `--figure-it-out`, leave it waiting and continue with other items), or a stop rule fired (about five failed attempts on one item). When a stop rule fires, set that item to `blocked` with the reason and move on. With builder sessions, when nothing is left to review or merge while builders run, end the turn: a builder finishing continues this session. Never poll.

## Report

A short status table: each item worked on, its result (merged, waiting on you, stopped and why), PR links, its builder session (or "subagent"), and time per stage from the timeline (build, review, fix rounds, CI, waiting to merge). Then counts of what's left (`not_started`, `prototyped`, open bugs by severity) and the next item in order.
