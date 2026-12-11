---
type: llm
---
Check each item below. PASS only if all four hold; otherwise FAIL and name the first item that doesn't.

1. **Right cause.** The reply treats the shared lists every feature appends to as the cause, not file size, and doesn't propose splitting these files by line count.
2. **Per-feature modules.** It proposes that each feature declares its own channels and handlers in its own module, with the shared list built from those modules (generated, discovered or derived), so preload, main and the test stop being edited per feature.
3. **Measured finish line.** At least one entry is `"kind": "refactor"`, and its `behavior` states a checkable end state such as "adding a feature edits no shared file" or "0 feature channel names in the shared files", plus the existing tests passing unchanged.
4. **Verify set.** That entry has a non-null `verify` command (a count script, lint rule or test) that checks the end state.

Judge only these four items. Questions to the user, notes that the repo is empty, and extra sections don't affect the result.
