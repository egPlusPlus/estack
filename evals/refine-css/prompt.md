---
name: refine-css
tags: [output, refine, refactor]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---
/estack:refine renderer/app/globals.css is 684 lines, 12 PRs touched it, and it conflicted twice. Move each component's styles next to that component so globals.css keeps only tokens and the reset. Nothing should look different.
