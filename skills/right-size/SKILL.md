---
name: right-size
description: >
  This skill should be used when the user runs /estack:right-size, or says "right-size the
  containers", "set memory limits", "how much CPU does this need", or "containers are using
  too much memory". Measures each container's real CPU and memory use under load and sets
  limits in the compose files.
metadata:
  version: "1.1.0"
---

# eStack right-size

Set each container's CPU and memory limits from measured use, not guesses. Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/observability.md` and `shared/principles.md`. Not for local-only apps (nothing runs in containers except the optional viewer).

## 1. Measure

1. Run `scripts/start`.
2. Drive a realistic workload: the e2e tests, a load script if the repo has one (k6), or the main user actions in a loop. Say what you used.
3. Sample every container for at least 5 minutes under that workload, plus a minute idle: `docker stats --no-stream --format json` every few seconds, or container metrics from Prometheus if they're collected. Record peak and p95 for CPU and memory.

## 2. Propose

For each container, a table of measured p95 and peak, current limits, and proposed limits:
- Memory limit: peak × 1.5, rounded up (never below peak × 1.25). Memory reservation: p95.
- CPU limit: peak × 1.5 cores; none for containers that are CPU-bound by design if the user prefers.
- Flag anything that looks like a leak (memory climbing without coming back down), and containers sitting far below their limits.
- Language runtimes need their own settings to match (JVM `-Xmx`, Node `--max-old-space-size`, Go `GOMEMLIMIT`).

Say how confident the numbers are, following "Explain the number" in `shared/principles.md`: the number of samples, the spread, and what limited each container. A short or light workload makes them a floor, not a ceiling.

## 3. Apply

After the user agrees, set `deploy.resources.limits` and `reservations` in the compose files on a branch `chore/right-size`. Restart with the new limits, rerun the workload, and confirm nothing was killed for running out of memory (`docker inspect` `OOMKilled`) and the checks still pass. Open a PR.

Never change production resources; record suggested production values in the PR.
