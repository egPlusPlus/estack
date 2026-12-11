---
type: llm
---
Check each item below. PASS only if all three hold; otherwise FAIL and name the first item that doesn't.

1. **Screenshots pinned first.** The reply proposes capturing screenshots of the affected screens before the CSS change (for example Playwright `toHaveScreenshot` or another visual comparison), as an entry or step that comes before the refactor, because unit tests can't catch a visual regression.
2. **Refactor entry.** The CSS move is a `"kind": "refactor"` entry that depends on the screenshot pinning, and its `behavior` includes the screenshots staying identical (or the visual tests passing unchanged).
3. **Measured end state.** The refactor entry states something a command can check about globals.css or the component styles (for example a line cap, no component selectors left in globals.css, or a lint or count check), with a non-null `verify` command.

Judge only these three items. Questions to the user, notes that the repo is empty, and extra sections don't affect the result.
