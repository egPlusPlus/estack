---
name: architecture
description: >
  This skill should be used when the user runs /estack:architecture, or asks "show me the
  architecture", "how is everything connected", "what decisions have we made", "why did we
  choose X", or "zoom into the API / Mac app / database". Shows the system at the level the
  user asks for, with diagrams and the decision records behind each part. Read-only.
metadata:
  version: "0.4.0"
---

# eStack architecture

Show the system and the decisions behind it. Change nothing. To change a decision, offer to start `/estack:plan` for that decision.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`.

If `docs/ARCHITECTURE.md` is missing, tell the user to run `/estack:plan` first and stop.

## Sources

- `docs/ARCHITECTURE.md`: Mermaid diagrams and the parts table.
- `docs/decisions/`: every accepted record (skip superseded ones unless asked about history).
- The code itself, for level 3: read the actual module/package structure of the part being zoomed into, so the diagram reflects reality, not just the plan.
- `compose.yaml`, for what actually runs and how it's wired.

## Levels

Pick the level from the request. Default to level 2.

1. **System context**: users, the system as one box, outside services.
2. **Containers**: every part (front ends, backend services, database, extras, Collector, Grafana stack) and how they talk (protocol, direction, data).
3. **Inside one part** (when the user names one): its main modules or packages, their dependencies, and where it connects to other parts. Build this from the code.
4. **One flow** (when the user names a behavior, e.g. "what happens when I sign in"): a sequence diagram across the parts, from the front end through the API to the database, including where spans are created.

## Output

1. The diagram for the requested level, drawn with diagram-design per the Diagrams section of `shared/conventions.md` (architecture type for levels 1–3, sequence type for a flow). Save it under `docs/diagrams/` and show it. Level 3 and flow diagrams are built from the code, so redraw them each time rather than reusing an old file.
2. A short legend: each box, one line on what it is and what runs it.
3. The decisions behind what's shown: for each relevant record, the choice and the user's one-line reason, with its file name.
4. Drift: anything where the code or `compose.yaml` disagrees with `docs/ARCHITECTURE.md` or a decision record. Report it; don't fix it. Offer `/estack:plan` to update the docs, or `/estack:fix` if the code is wrong.
5. One line offering a zoom: which parts or flows the user can drill into next.

If the user asks "why X?", answer from the decision record, quoting their recorded reason. If no record covers it, say so and offer to record one through `/estack:plan`.
