---
name: refine-refactor
tags: [output, refine, refactor]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---
/estack:refine Remove every `any` and every `as` cast from our TypeScript code across src/api, src/ui and src/jobs.
