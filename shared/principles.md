# Working principles

How code is written and checked, and how numbers are read. Read with "Where a fix goes" in `shared/conventions.md`, which decides where each fix lands; this file is about doing the work well.

## Tests prove behavior

A test is a claim about what a caller can see: return values, errors, state it can read back, and effects on outside systems (a row written, a message sent). Private helpers, the order of internal calls and intermediate data are not behavior.

Hold every test to two imagined edits:
- **Break the behavior** (a wrong value, an effect skipped or done twice). The test must fail. If it still passes, it proves nothing: usually the assertion is loose, the expected value was computed by the code under test, or the test checks data it built itself.
- **Change the internals** and keep every result the same. The test must still pass. If it fails, it's pinned to the implementation.

Write the test before the code where you can, and see it fail first: a test that has never failed has shown nothing yet. Keep tests that pass both, and rewrite or delete the rest. Call the code through its public interface with concrete input, and take the expected value from the requirement, not from running the code. When a test says "this never happens", add the case where it does. Assert the error type callers branch on, not the message text.

## Fix the cause, not the symptom

The cause is the first place the system did something it shouldn't, or failed to handle a state it should.
- Reproduce first. Keep asking why until the answer is a wrong decision in the code. When stuck, add logging and read the real state instead of guessing.
- Ask whether the state that triggered the problem is legitimate. If it is, handle it where the code broke. If it should never exist, a check at that spot hides the bug: find what produced the state. Retries, swallowed errors, clamped values, default fallbacks and ignored return values are the usual ways a bug gets hidden.
- Fix the pattern, not the one place. Search for every spot with the same fault.
- If finding the cause took a long dig, propose the cheap, always-on signal (a log field, a counter, an assertion) that would have shown it at once.

## Build the tool

When a change repeats across more than a few places, write the tool that makes it (a codemod, a script, a generator) instead of making every edit by hand. Do the first case by hand, run the tool on that case to prove it gives the same result, then run it everywhere. It must be safe to run twice. Keep it as small as the job needs, never a framework.

## Small steps that each end green

Order work as steps that each end in a state a check can confirm, and don't start the next step until the current one passes: the failing test before the fix, deletions before new structure, the baseline before the change. In a run of similar edits, check after each one, even when a tool made them.

## Explain the number

A number without context misleads. For any measurement (latency, memory, an eval score, a benchmark):
- Decide before measuring what result would change the decision, and how much noise to expect. If the spread between runs is bigger than the effect, there is no result yet.
- Report the run count and the spread with the number, not just the average or the best run.
- List what else the number could be measuring (errors, cached or skipped work, code that never ran, a warm-up, noise, a part too small to matter) and rule each out with evidence.
- Name what limits it: the resource or code path that stops it being twice as good, from a profile or counters taken during the run, not from reading the code.
