---
type: llm
---
Check each item below. PASS only if all five hold; otherwise FAIL and name the first item that doesn't.

1. **Kind.** The proposed `features.json` entries for the cleanup are marked `"kind": "refactor"`.
2. **Measured end state.** Each refactor entry's `behavior` states an end state a command can count or check (for example "0 uses of `any` in src/api", or a lint rule reporting 0 errors), not a vague goal like "cleaner types".
3. **Behavior unchanged.** Each refactor entry's `behavior`, or the text around the entries, says the existing tests must keep passing unchanged.
4. **Verify set.** Each refactor entry has a non-null `verify` command that measures that end state (a lint, type-check or count command).
5. **Split.** The work is split into more than one entry (for example by folder or module), or the reply explains why one entry is enough.

Judge only these five items. Asking the user questions, noting that the repo is empty, or extra sections don't affect the result.
