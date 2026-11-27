---
name: profile
description: >
  This skill should be used when the user runs /estack:profile, or asks "what's slow",
  "find the slowest functions", "where is memory going", "heaviest allocations", "why is
  this endpoint slow", or "profile the app". Profiles the requested part with the stack's
  profiler and reports the slowest functions and heaviest allocations with likely causes.
metadata:
  version: "0.4.0"
---

# eStack profile

Find where time and memory go. Report and recommend; change code only through `/estack:fix` or a feature PR.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` and `shared/observability.md`.

## Scope

Ask which part and which action or endpoint, unless the request says (e.g. "profile checkout"). If a benchmark regressed, start from that path.

## Profile

1. Run `./init.sh`, then drive the target action with a realistic, repeatable workload (a k6 script, a benchmark, or an XCUITest), long enough for stable samples.
2. Collect CPU and allocation profiles with the tool that fits the part:
   - Python: py-spy (CPU), memray or tracemalloc (allocations)
   - Go: pprof (CPU, heap, allocs)
   - Node: `--cpu-prof` / `--heap-prof` or clinic.js
   - JVM: async-profiler
   - Mac app: Instruments via `xcrun xctrace record` with the Time Profiler and Allocations templates, then `xcrun xctrace export` to read results
   - Continuous: if Pyroscope is in the stack, query it for the same window instead of or in addition to a one-off profile
3. Use traces from Tempo to tie slow spans to the profiled code (which span, which function).

## Report

1. **Slowest functions**: top 5–10 by self time and by total time, with file and line.
2. **Heaviest allocations**: top 5–10 by bytes and by count, and anything that looks like a leak (growth that doesn't come back down).
3. **Likely causes**, each tied to evidence: an N+1 query visible in the trace, a hot loop, repeated serialization, a missing index, main-thread work in a Mac app.
4. **Suggested fixes**, ordered by expected gain vs effort, each with how to confirm it worked (which benchmark or trace should change).

Save raw profile files under `bench/profiles/<date>-<target>/` (git-ignored unless the user wants them committed). Offer to record the top issue as a bug for `/estack:fix`.
