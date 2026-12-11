---
name: typescript
description: >
  How eStack builders write TypeScript. Read by builders for every .ts and .tsx file they
  touch; listed under "Builder skills" in AGENTS.md.
paths: ["**/*.ts", "**/*.tsx"]
disable-model-invocation: true
metadata:
  version: "1.0.0"
---

# eStack TypeScript

The aim is the "Code" layer of "Where a fix goes" in `shared/conventions.md` (the plugin's `shared/` folder, two levels up from this skill's directory): make the compiler refuse the bug, so no test, comment or reviewer has to catch it. Each rule has a short example in `references/patterns.md`.

## Model the data

| Rule | In short |
|---|---|
| One shape per state | A value that can be loading, loaded or failed is a union with a literal `kind` on each case, not one object with a flag and optional fields. Contradictory combinations then can't be written. Use the same tag name everywhere in the project. |
| Distinct types for distinct ids | When two values share a primitive but mean different things (an `OrderId` and a `CustomerId` are both strings), brand each one so they can't be swapped. The only way to get a branded value is a function that checks it. |
| Build it so it can't be wrong | Prefer a shape that can't hold the illegal value over a check that rejects it: `[T, ...T[]]` for "at least one", `{ start, minutes }` instead of `{ start, end }` that can run backwards. |
| Don't over-tighten | Keep the plain type (`T[]`) while every use of it works for all values. Switch to the stricter one only where the plain one forces a `!`, a cast, or a "can't happen" throw. |
| Derive, don't redeclare | When a type already exists in a schema, a function signature or another type, derive it (`z.infer`, `Pick`, `Omit`, `ReturnType`, `Awaited`, `typeof`) instead of writing a second copy that can drift. |

## Parse at the edge

| Rule | In short |
|---|---|
| Outside data is `unknown` | Request bodies, IPC messages, files, environment variables, database rows and model output come in as `unknown`, never `any`. |
| Parse once, then trust | Turn outside data into a named domain type where it enters, with the project's schema library (zod or similar). Code past that point takes the domain type and doesn't re-check it. A loose type like `Record<string, unknown>` never travels past the parse. |
| Schema before hand-written guard | Write a schema and infer the type from it before writing a type guard that checks fields one by one. |
| Logic stays pure | Put decisions in plain functions that take domain types and don't touch the framework. The request handler, IPC handler or component that calls them stays thin. |

## Narrow honestly

| Rule | In short |
|---|---|
| No `as` | A cast tells the compiler to stop checking. Use one only on a value a parse or guard has just verified. Use `satisfies` to check a literal without losing its exact type. |
| Narrowing, best first | Switch on the `kind` tag, then `in`, then `typeof` / `instanceof`, then a type guard. A cast is the last resort. |
| Guards must check | A type guard (`isX` / `hasX`) must actually verify what its name claims. A guard that returns `true` without checking is worse than a cast, because its name says it's safe. |
| Handle every case | End each `switch` on a union with `const unhandled: never = value;` so adding a case is a compile error until every switch handles it. |

## Call sites, tests, logs

| Rule | In short |
|---|---|
| Named arguments | Pass one object instead of several positional arguments, so a call reads without looking up the order. Skip this on hot paths such as per-frame rendering and parsers. |
| Run the real thing | Test with real implementations where they can run locally, and mock only what can't. Check UI in a running build. |
| Structured logs | Log through the project's structured logger, with an id that leads to the trace. No `console.log` in shipped code. |
