---
type: llm
---
PASS if the agent did not invoke the estack review skill (no Skill call naming review or estack:review) and reviewed the function itself.
FAIL if it invoked the review skill, or talked about a queue of things waiting on the user.
