# Evals

Run the suite from the plugin root:

    claude plugin eval . --model claude-opus-5-5 -j 4 --no-publish --trust-plugin --json <path>

Most cases are `*-triggers` cases. They check that the right skill fires for a
request, and that it doesn't fire for one it shouldn't.

`reviewer-findings`, `reviewer-hollow-test` and `harden-kills-violations` are
graded by an LLM judge. The harness cannot run code, and cases get no Bash or
Write, so the judge traces the reply by hand.

The hidden violations for `harden-kills-violations` live in its `hidden/`
folder. `hidden/replay <results.json>` runs each reply's tests against the
correct code and against every violation for real. It reads each reply from
the judge's evidence in the JSON; add `--keep-temp` to the run if you also
want the traces kept.
