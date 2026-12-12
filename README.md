# eStack

Build the whole app in one pass from a design you've checked, run it for real, then spend rigor only where a mistake is costly.

## How to use it

### Starting a project

| Stage | What happens | Command | Done when |
|---|---|---|---|
| 1. Define | You write an architecture and a prototype covering every screen you intend to ship | (yours) | Both exist |
| 2. Validate | Walk real tasks through the prototype with real content, try each risky technical assumption with throwaway code, cut what the first version doesn't need, answer every open product question | (yours; `/estack:build` asks about what's left) | No assumption is untried and no question is open |
| 3. Set up | The repo gets its scripts, strict defaults and CI | `/estack:greenfield` | `scripts/check` passes |
| 4. Build in one pass | One session builds every screen and flow from the two documents, with tests and mock data where needed | `/estack:build` | It builds and the checks pass, inside the test budget |
| 5. Run it for real | You use the app with a real key and real content, and note what's broken or missing | `/estack:start` | You have a written list |
| 6. Fix and harden | Work the list, then harden the risky parts: secrets, trust boundaries, migrations, the real path to outside services | `/estack:grind`, `/estack:harden <area>` | The list is empty and each risky area is tested and reviewed |
| 7. Use it | Record problems as they happen and decide which matter | `/estack:build <feature>`, `/estack:harden bug-…` | You're living with what's left by choice |

Stages 2 and 5 are yours. They need your judgment about the product, and nothing downstream makes up for skipping them: a design gap found in review costs a round per PR, and an app that only ever ran against mocks hasn't been shown to work.

### Changing an app that exists

| Change | How |
|---|---|
| A small tweak (copy, layout, one behavior) | Ask for it directly. Run the app, merge when CI passes. No entry, no review. |
| A new page or feature | Update the prototype for it first, then `/estack:build <feature>`. It builds the whole feature in one pass, runs it, and merges when CI passes. |
| A rework of existing behavior | Check that tests cover what must stay the same (add them first if not), then `/estack:build <the rework>`. |
| Anything touching secrets, a trust boundary, migrations or data deletion | The same, then `/estack:harden` on the branch before it merges. |
| Several unrelated items waiting | Put them in `features.json` and run `/estack:grind`. |
| Something to see before deciding | `/estack:prototype`, then `/estack:harden` if you keep it. |

### What to avoid

- **Building an app one behavior at a time** from a list written before any code exists. The list guesses, and each builder sees one entry instead of the design.
- **Parallel builders on a small codebase.** They create the merge conflicts that then seem to need refactors. `/estack:grind` runs one builder unless you raise `--parallel`.
- **Work no user would notice,** unless it unblocks something they would.
- **Turning every lesson into tooling.** A custom lint rule or generator is code you maintain. Most lessons are one line in `AGENTS.md`.
- **The same rigor everywhere.** A CSS move doesn't need what key storage needs.
- **Schema, services or screens built ahead of need.**
- **Unattended runs with open questions:** product choices, who merges, and a spend limit where you pay for the model. Agents can't cap spend.
- **Calling something done that has never run for real.**
- **A slow or flaky test suite.** It taxes every change after it. Fix it before anything else.

## Commands

| Command | What it does |
|---|---|
| `/estack:greenfield` | Sets up a new project with the bare necessities: `features.json`, `bugs.json`, `AGENTS.md`, start, restart and check scripts, strict types, lint and CI, and telemetry where the app has a server. With an architecture or prototype folder present, hands off to `/estack:build`. |
| `/estack:brownfield` | Adopts an existing project: records what it does in the README and its open work and bugs in the lists, adds what eStack needs without disturbing how it runs, and suggests gaps. |
| `/estack:build [page or feature]` | Builds the whole app from the architecture and prototype in one pass, or one whole page or feature in an existing app. Checks the inputs with you first, writes tests as it goes, runs the result for real, and proposes a short list of what's left. |
| `/estack:doctor` | Checks that the repo is ready for a run: tools, files, scripts, a green `main`, a test suite inside its time budget and stable over repeated runs, a workable list, branch protection, permissions, Docker resources, builder skills and models. Read-only unless you approve a fix. |
| `/estack:plan [path]` | Compares the architecture and prototype with the running app and writes a short, ordered `features.json` of what's missing, for your approval. Product choices are answered before the list is approved. For an app that isn't built yet, it points to `/estack:build`. |
| `/estack:refine` | Makes a task deeper, not bigger: offers what a top professional would add, names the rawest sources, the tools, and checks with pass bars. Adds entries for what you asked for and the offers you pick. Runs only when you type it. |
| `/estack:prototype [id or description]` | Makes a feature work as fast as possible on `proto/<id>`. No tests. Shortcuts are marked `PROTO:` for harden to remove. |
| `/estack:harden [branch, feature id or bug id]` | Finds which tests exist, then strengthens the change in order: code, then static checks, then minimal prose. Ends with a PR reviewed by a different agent, two rounds at most. |
| `/estack:grind [ids] [--parallel N] [--figure-it-out]` | Works through a short list of open features and bugs, one builder at a time by default, each in its own worktree. CI decides; a separate reviewer agent also checks risky changes; only the main session merges. Anything else agents notice comes back as suggestions for you, not as new work. `--figure-it-out` lets agents settle decisions a quick throwaway prototype can answer while you're away; it asks you everything else before you leave. |
| `/estack:start [--restart [service] \| --all]` | Runs `scripts/start`, or `scripts/restart` with `--restart`, and confirms the app is healthy. |
| `/estack:observe [logs] [service, trace id or text]` | Where telemetry is on: opens the live metrics in Grafana and summarizes rates, errors and latency; with `logs`, groups recent errors with their traces. |
| `/estack:right-size` | For apps that run in containers: measures each container's CPU and memory under load and sets limits in the compose files. |
| `estack:refactoring` | The rules builders follow for `"kind": "refactor"` entries: a finish line a command can measure, behavior pinned first, callers moved then the old code deleted, splitting by responsibility rather than size, and the smallest check that keeps the old shape out. Builders get it automatically; type `/estack:refactoring` to load it yourself. |
| `estack:typescript` | Not a command. The TypeScript rules builders follow for every `.ts` and `.tsx` file, with an example per rule. Listed under "Builder skills" in `AGENTS.md`. |

## Where a fix goes

Every problem is fixed at the highest layer that can hold it:

1. **Code**: better architecture, stronger types and invariants, clear boundaries. Agents copy what exists and take the shortest path, so make the easy thing the right thing, and problems disappear for good.
2. **Static checks**: tests, lint rules and CI. Cheap ways to catch problems early, as long as the check itself is cheap: a new one has to earn its place (the mistake keeps happening, the check is small, and the suite stays inside its time budget).
3. **Prose**: comments, `AGENTS.md`, rules. For what can't be enforced, and for what would cost more to enforce than it saves. Kept minimal.

How builders write and test the code within that order (tests that prove behavior, fixing causes rather than symptoms, running it for real) is in `shared/principles.md`.

## Who checks what

- **builder** builds, hardens or fixes one item in its own worktree and opens a PR. It never merges.
- **CI** checks every change, and is required by branch protection, so it holds even if an agent ignores a rule.
- **reviewer** checks risky changes and hardened PRs it didn't write, and reports only problems it proved by running something. Two rounds at most; after that you decide.
- **You** decide what becomes work. Agents propose entries, checks and refactors; none enters the list without your yes.

## What it creates in your repo

| File | Purpose |
|---|---|
| `features.json` | Open work only: behavior, kind (`feature` or `refactor`), status (`not_started` → `prototyped` → `in_review`), branch, verify command, PR. An entry is removed when its PR merges. |
| `bugs.json` | Open defects someone saw or proved: expected vs saw, severity, regression test. Removed when fixed. |
| `README.md` feature section | What the app does: one line per capability, updated in the same PR as the feature |
| `AGENTS.md` | Commands, the test budget, models, and the rules code can't hold (`CLAUDE.md` points to it) |
| `PROGRESS.md` | Handoff note for the next session |
| `scripts/start`, `restart`, `check` (full or `--changed`), `setup-worktree` | Running and checking the app, and readying a worktree from the package cache, as code |
| `scripts/check-trace`, `compose.observability.yaml` | Only where telemetry is on: Grafana, Tempo, Loki, Prometheus and the OpenTelemetry Collector in one container |
| `.estack/` | Local run state, git-ignored |

## Defaults

- One builder at a time. Review for risky changes, CI for everything.
- A test budget: `scripts/check` in 5 minutes and e2e in 10, unless `AGENTS.md` says otherwise. A slow or flaky suite is fixed before any other work.
- OpenTelemetry from the first commit for apps with a server, in its own container. Local-only apps get no telemetry unless you ask for it.
- Servers run in Docker. Local-only apps need no Docker.
- PRs touching auth, payments, migrations, data deletion or secrets wait for you to merge.

## Requirements

`git`, the GitHub CLI (`gh`) logged in, and Docker (Docker Desktop, Colima or OrbStack) unless the app is local-only.
