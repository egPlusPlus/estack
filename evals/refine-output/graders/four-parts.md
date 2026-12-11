---
type: llm
---
Check each item below. PASS only if all six hold; otherwise FAIL and name the first item that doesn't.

1. **Additions.** At least 2 things a top professional would do that the request didn't ask for, each specific to this task (a vague line like "follow best practices" or "write clean code" doesn't count).
2. **Raw sources.** At least 2 primary sources to start from instead of the user's summary: a named standard or spec, the project's own code or data, real user data, or an official guideline. Naming them is enough; they don't have to be quoted.
3. **Tools and methods.** At least 2 specific, named tools, libraries or techniques (for example a test runner, a linter rule, an analysis method), not categories like "testing tools".
4. **Checks with pass bars.** At least 2 checks, and every check listed states a measurable bar: a number, a threshold, a count such as "0 violations", or an exact pass/fail condition.
5. **Entries.** At least one `features.json` entry (JSON or a clear entry-by-entry list) with an `id` and a `behavior`.
6. **Observable behavior.** Each entry's `behavior` describes an outcome someone could check from outside the code, not a task to do (for example "the first painted frame is dark", not "add a dark theme").

Judge only these six items. Asking the user questions, noting that the repo is empty, or adding extra sections doesn't affect the result.
