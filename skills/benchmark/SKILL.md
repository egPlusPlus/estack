---
name: benchmark
description: >
  This skill should be used when the user runs /estack:benchmark, or asks to "set a
  performance baseline", "did this get slower", "check for a performance regression",
  "load test the API", or "benchmark X". Establishes baselines stored in the repo and
  compares current performance against them with repeated runs and thresholds.
metadata:
  version: "0.4.0"
---

# eStack benchmark

Measure performance against a stored baseline. Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` and `shared/observability.md`.

Modes, from the request:
- **Baseline**: no `bench/baseline.json`, or the user asks to set or reset one.
- **Compare** (default): run benchmarks and compare against the baseline.

## Benchmarks

Live under `bench/` in the repo. If none exist, propose a small starter set, confirm it with the user, and add it via a PR:
- **Backend load**: k6 scripts for the main endpoints (requests per second, p50/p95/p99 latency, error rate). k6 can export to the Grafana stack.
- **Function level**: the stack's benchmark tool (pytest-benchmark, Go's `testing.B`, Vitest bench, package-benchmark for Swift) for hot paths.
- **CLIs**: hyperfine.
- **Mac apps**: XCTest `measure` blocks or package-benchmark for launch time and key actions.

## Run

1. Run `./init.sh` so the stack is up and in a known state. Use realistic seed data (record how much in `baseline.json`).
2. Warm up, then run each benchmark at least 5 times. Record median and spread, not a single number.
3. Note the environment (machine, OS, CPU, whether on CI) with the results. Compare only like with like; if the environment differs from the baseline's, say the comparison is unreliable.

## Baseline

Write `bench/baseline.json` with each benchmark's median, spread, units, the commit SHA, date, environment, and the threshold (default: 10% worse is a regression; tighter for critical paths if the user wants). Commit on a branch and merge via PR.

## Compare

Report each benchmark: baseline vs current, change in percent, and whether it's within noise, improved, or regressed (beyond both the threshold and the run-to-run spread).

For a regression:
1. Find the commit range since the baseline, and bisect if it's cheap enough to rerun.
2. Record it in `bugs.json` (`found_by: benchmark`, `expected`/`saw` with the numbers), via the main session on `main`.
3. Suggest `/estack:profile` on the regressed path to find why.

## Use from build-feature

When a feature's parts include a path covered by a benchmark, build-feature may run the compare mode before merge; a regression beyond the threshold blocks the merge like a failing test unless the user accepts it (record the acceptance and update the baseline).
