---
name: plan
description: >
  This skill should be used when the user runs /estack:plan, says "I have an idea",
  "help me plan a project", "sharpen this idea", "what should we build", "pick a stack",
  "I want a web app", "I want a Mac app", or wants to revisit the plan, features, or
  architecture decisions. Sharpens the idea, defines features, and designs the architecture
  in three approved stages, writing docs only (no code).
metadata:
  version: "0.4.0"
---

# eStack plan

Turn a rough idea into an agreed plan in three stages. Each stage ends with the user's approval before the next starts. Write documents only; never write application code here.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` and `shared/templates.md` before writing anything.

If `docs/PLAN.md` already exists, this is a revisit: ask which stage the user wants to change, edit the existing files, and supersede decision records rather than rewriting them.

## Stage 1: Sharpen the idea

1. Start from the problem, not the solution. Ask, in one round:
   - Who has this problem, and in what situation?
   - What do they do about it today, and what does that cost them (time, money, frustration)?
   - What would make this a success in their eyes?
2. Then go deeper, not bigger. Tell the user:
   - What a seasoned product engineer would add here that they haven't asked for (a missing user type, an edge case, a simpler first version, a reason the problem may not be what it seems).
   - What raw evidence would sharpen the idea (talking to a real user, looking at how they work now, existing tools they've tried).
3. Agree on success criteria, non-goals, and the riskiest assumption.
4. Write `docs/PLAN.md` from the template. Show it and revise until approved.

## Stage 2: Features

1. List features as observable behaviors (outcomes, not tasks), each small enough for one reviewable PR.
2. Mark `depends_on` and order features so the riskiest assumption is tested early.
3. Feature zero is always `skeleton-00`: the walking skeleton, one action through every part of the system ending in a trace in Grafana. Its behavior is filled in after Stage 3 decides the parts.
4. Leave `parts`, `test_level` and `verify` as `null` for now; set `touches_ui` and `risky` where already clear.
5. Write `features.json` and create an empty `bugs.json` (`[]`). Show the list and revise until approved.

## Stage 3: Architecture

Work through three decisions. For each choice inside them:
- Lay out the options, recommend a default with a one-line reason, and ask what the user prefers and why. Record their reason.
- If an experiment can settle the choice (performance, fit, ease of use), don't ask. Start `prototyper` subagents in parallel, one per option, each building a throwaway prototype in a temporary directory outside the repo. Recommend based on what they observed, and show the evidence.
- Leave preference questions (what the product should do, what the user wants to maintain, cost) to the user.
- Point out how choices constrain each other as they come up (a web front end needs a backend; iCloud sync rules out a web version without adding a backend).
- Write one decision record per choice in `docs/decisions/`.

**Decision 1: Front end.** Ask what people will use: web, Mac native, none (API or background service only), or several. Then run the matching walkthrough for each: `shared/frontend-web.md`, `shared/frontend-mac.md`. If the user asks for a platform with no walkthrough (iOS, Windows, CLI, Android), adapt the closest one and say so.

**Decision 2: Backend.** Run `shared/backend.md`, starting with whether a backend the user runs is needed at all.

**Decision 3: Connecting them.** Only if there is a front end and the project's own backend: run `shared/connecting.md`.

**Fixed requirements** (state them, don't ask):
- Servers and development infrastructure run in Docker. Front ends run where their platform requires.
- OpenTelemetry from the first commit, with a local Grafana stack (see `shared/observability.md`).
- Prefer open-source, self-hostable tools over vendor-hosted services. Platform frameworks (SwiftData, CloudKit) are acceptable when the user chooses them knowingly.
- If the project is too small to justify this setup (a single script), say so once, then follow the requirements unless the user overrides.

Then:
1. Write `docs/ARCHITECTURE.md` from the template: level 1 and level 2 Mermaid diagrams, and the parts table with ids. Then draw both levels with diagram-design (see Diagrams in `shared/conventions.md`), save them under `docs/diagrams/`, and show them to the user for approval.
2. Fill in `skeleton-00`'s behavior and each feature's `parts` using those ids. Flag any feature that touches more than two parts as a candidate to split.
3. List the testing approach: which test levels the project uses (unit, integration, contract, e2e) and for which parts.
4. Show the architecture and decisions. Revise until approved.

## Finish

Commit nothing (there may be no repo yet). Tell the user briefly:
- what was decided, with the decision record count
- how many features, and which one tests the riskiest assumption
- any open decisions left for later
- that `/estack:start` sets up the repo from this plan, and `/estack:frontend-design` sets the visual style before any UI is built
