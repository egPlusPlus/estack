---
name: refine-shared-list
tags: [output, refine, refactor]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---
/estack:refine Merges keep conflicting in src/shared/ipc.ts, src/main/preload.ts, src/main/main.ts and tests/unit/ipcHandlers.test.ts (8 conflicts each in the last 45 merges), even though none is over 370 lines. Every new feature adds its IPC channel name, a preload method, a handler registration and a line in the test's expected-channel list. Fix it so parallel features stop conflicting.
