---
name: review-negative
tags: [trigger, review, negative]
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---
Review this function for bugs before I commit it:

```swift
func clamp(_ value: Int, to range: ClosedRange<Int>) -> Int {
    min(max(value, range.lowerBound), range.upperBound)
}
```
