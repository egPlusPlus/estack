---
name: test
description: >
  This skill should be used when the user runs /estack:test, or asks "how healthy are our
  tests", "find flaky tests", "why is the test suite slow", "what isn't tested", or "do our
  tests actually catch bugs". Audits the test suite for flaky, slow, missing and ineffective
  tests, reports findings, and proposes fixes as pull requests.
metadata:
  version: "0.4.0"
---

# eStack test

Check the health of the whole test suite. Report first; change things only through PRs the user agrees to.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`.

Run independent checks in parallel with subagents where they don't share state (e.g. one per part).

## Checks

1. **Flaky tests**: run the full suite several times (at least 3, more for suspects) on unchanged code, and check recent CI history (`gh run list`, failed runs on `main`). A test that both passes and fails on the same commit is flaky.
2. **Slow tests**: collect per-test durations from the runner; list the slowest and the total suite time per part.
3. **Gaps**:
   - Features with `status: merged` but no `verify`, or whose verify test doesn't exist.
   - Bugs with `status: fixed` but no `regression_test`.
   - Coverage per part, using the stack's coverage tool, with uncovered code paths in critical areas (auth, payments, data writes) called out.
   - Behaviors only tested at a lower level than they need (a user flow with unit tests but no e2e).
4. **Tests that can't fail**: run mutation testing on critical areas with the stack's tool (e.g. Stryker for JS/TS, mutmut for Python, go-mutesting for Go). Report surviving mutants: code that changed without any test noticing. Skip if no tool fits the stack and say so.
5. **Weak assertions**: tests that only check something exists, isn't empty, or doesn't throw.

## Report

A short report with counts and the top items in each category, worst first, each with file and test name.

## Follow-up

- For each problem worth fixing, propose a concrete fix (quarantine and fix a flaky test, speed up a slow fixture, add a missing e2e test, strengthen an assertion).
- Record real defects found along the way in `bugs.json` (`found_by: test`), via the main session on `main`.
- With the user's agreement, make the fixes on a `test/<topic>` branch, one PR per topic, reviewed and merged like any other PR. Never delete a test to make the suite healthier.
