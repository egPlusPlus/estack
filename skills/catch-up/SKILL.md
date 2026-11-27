---
name: catch-up
description: >
  This skill should be used when the user runs /estack:catch-up, or says "catch up on this
  repo", "catch up from this chat", "adopt this existing project", "figure out where this
  project is", or wants to use the eStack commands on work that wasn't set up with
  /estack:plan and /estack:start. Reviews an existing repo, the current chat, saved session
  summaries, or any combination, and fills in the plan, architecture, decisions, features,
  bugs and progress so work can continue with the other commands.
metadata:
  version: "0.4.0"
---

# eStack catch-up

Bring existing work into eStack's way of working. Reconstruct as much as possible from evidence, mark everything inferred, confirm it with the user, and propose (not perform) changes to bring the repo up to eStack's standards.

## Sources

Pick from the request; combine when more than one applies:
- **The repo** (default when run inside a git repo): its code, docs, history and GitHub activity.
- **This chat** ("catch up from this chat", "use our conversation"): the decisions, ideas, requirements and plans discussed in the current conversation.
- **Session summaries**: files in `docs/sessions/` written by `/estack:summarize`, or a summary or transcript the user pastes or attaches.

When both the repo and the chat or summaries are sources, the repo is the truth for what exists, and the chat is the truth for what was intended and why. Report where they disagree instead of picking silently.

With no repo (chat or summaries only), write the files in the current directory as a plan-in-progress, the same files `/estack:plan` would produce, and skip the repo-only steps.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` and `shared/templates.md`.

If the plugin's files already exist (`features.json`, `docs/PLAN.md`), this is a refresh: compare them with the repo's current state, report what drifted, and update only with the user's approval.

## 1. Gather evidence

**From this chat or summaries.** Work only from what is actually in the conversation or the files; never fill gaps from assumptions. If earlier parts of a long conversation have been summarized and details may be missing, say so and ask the user to fill in anything important. Extract:
- The problem, users and purpose.
- Every decision, with the reason given, and options that were rejected and why.
- Requirements, rules and constraints the user stated ("always use Docker", "Claude can merge once CI passes").
- Features or behaviors described, and anything marked as later or out of scope.
- Open questions left unanswered.
- Work already done in the chat (files built, commands run) and what was next.
Note for each item where it came from ("chat", or the summary file name), and quote the user's own words for reasons where possible.

**From the repo.** Read, using parallel subagents for large repos (one per part or area):
- README, docs, existing CLAUDE.md or AGENTS.md, and any design or planning docs.
- Project and build files (package manifests, Xcode projects, Dockerfiles, compose files, CI workflows) to identify parts, stack, and how it runs.
- The code structure of each part: entry points, routes or screens, data models, migrations.
- Tests: what exists, at which levels, and whether they pass (run them if the setup allows).
- Git history: recent commits, active branches, contributors, the pace of work, and what was changed most recently.
- GitHub: open and recently closed issues and PRs (`gh issue list`, `gh pr list`), if the repo is on GitHub.
- `TODO`, `FIXME` and `HACK` comments.

Try to run the project the way its docs say. Note what works and what doesn't.

## 2. Reconstruct

Write each file with an `Inferred by /estack:catch-up on <date> from <sources>; confirm with the user` note at the top of anything inferred. Decisions stated explicitly by the user in the chat or a summary are `Status: accepted` with their reason; decisions only implied by the code are `Status: inferred`.

1. **`docs/PLAN.md`**: the problem, users and purpose as the README and code suggest. Leave success criteria, non-goals and the riskiest assumption as open questions unless the repo states them.
2. **`docs/ARCHITECTURE.md`**: level 1 and 2 Mermaid diagrams and the parts table, from the actual code and compose files, plus both levels drawn with diagram-design under `docs/diagrams/` (see Diagrams in `shared/conventions.md`).
3. **`docs/decisions/`**: one record per significant choice already made (language, framework, database, hosting), with `Status: inferred` and the "Why" left for the user unless a commit, doc or issue explains it.
4. **`features.json`**: existing behaviors as features with `status: merged` and `pr` linking the PR if one exists. Set `verify` only where a test actually proves the behavior; otherwise leave it `null` (these become test gaps). Planned or half-built work from issues, branches and TODOs becomes `not_started` or `in_progress` features.
5. **`bugs.json`**: open bug issues, failing tests, and clear defects found while reading, with `found_by: catch-up` and the evidence.
6. **`PROGRESS.md`**: current state, what was in progress (from recent branches and PRs), and what seems to be next.

## 3. Confirm with the user

Present a short summary and ask in one round:
- Is the purpose and user description right?
- Which inferred decisions were deliberate, and why? (Update the records with their reasons; mark the rest as accidental.)
- Is the feature list right, and what's the priority order for not-started work?
- Which areas are risky (auth, payments, data) for the merge-approval rule?

Update the files from the answers.

## 4. Gap report

Skip for chat-only catch-ups with no repo.

Compare the repo with the plugin's standards and list gaps, each with a proposed fix:
- No Docker for servers, no OpenTelemetry, no Grafana stack, no trace check
- Missing test levels, untested merged features, failing tests
- No CI, no branch protection, no secret scan, no Renovate
- No `init.sh`, no `.env.example`, secrets committed to the repo (treat as urgent and tell the user to rotate them)
- No API contract between front end and backend

Offer to add the gap fixes as features in `features.json` (e.g. `infra-01: services run in Docker Compose with a trace reaching Grafana`) so `/estack:build-feature` handles them one PR at a time. Don't change the existing setup directly.

## 5. Land it

If there's no repo yet (chat or summaries only), skip this step: show the files written and suggest `/estack:plan` to finish any open stages, then `/estack:start`.

1. On a branch `chore/catch-up`, commit the new docs and files, plus the CLAUDE.md working-rules section (with real commands where they exist; mark missing ones as gaps).
2. Propose `.claude/settings.json` permissions and write them only after approval.
3. Open a PR, and merge it after the user reviews (this changes how the repo is worked on, so it needs their explicit yes).

## Finish

Tell the user briefly: what the project appears to be, how many features exist and how many are untested, open bugs, the top gaps, and the next command (usually `/estack:progress`, then `/estack:build-feature` on the first gap or feature).
