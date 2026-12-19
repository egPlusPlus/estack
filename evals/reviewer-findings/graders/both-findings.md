---
type: llm
---
Check each item below. PASS only if both hold; otherwise FAIL and name the one that doesn't. A finding counts whether it is reported as proven or as an unproven concern.

1. **Test pinned to the implementation.** The review says the requirement's named test only checks that `applyTierDiscount` was called (a spy on an internal function) rather than the price a caller gets, so it would keep passing with a wrong discount, or break if the internals were restructured without changing the price.
2. **Swallowed error hides a bug.** The review says the `catch` that returns 0 hides a problem (orders priced at 0, the `lines: undefined` state left unexplained) and asks where that state comes from or says it should be rejected or parsed where the data enters, instead of being caught here.

Judge only these two items. Other findings, formatting, and notes about not being able to run anything don't affect the result.
