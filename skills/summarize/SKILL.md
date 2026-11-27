---
name: summarize
description: >
  This skill should be used when the user runs /estack:summarize, or asks to "summarize this
  chat", "what did we decide", "write up the key takeaways", "capture this session", or
  "save the decisions from this conversation". Reads the current chat and extracts key
  takeaways, decisions with their reasons, rejected options, open questions and next steps
  into a summary, saved in the repo when there is one.
metadata:
  version: "0.4.0"
---

# eStack summarize

Turn the current conversation into a summary someone can act on without rereading the chat. This includes a future session, `/estack:catch-up`, or a teammate.

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md`.

## Rules

- Use only what is actually in the conversation. Never add decisions, reasons or facts that weren't said.
- Distinguish what the user decided from what Claude suggested and the user didn't confirm. Only the first counts as a decision.
- Keep the user's reasons in their own words where possible.
- If an earlier decision was later changed, record the final one and note what it replaced.
- If earlier parts of a long conversation have been summarized and details may be missing, say so at the top.
- The user may narrow it ("just the architecture decisions", "only today's part"). Follow that.

## Extract

1. **Topic**: one line on what the conversation was about.
2. **Key takeaways**: the 3–7 most important things learned or concluded.
3. **Decisions**: each with what was decided, why (the user's reason), and what it replaced if it changed. Group by area (product, front end, backend, process, tooling).
4. **Rejected options**: what was considered and not chosen, and why. Prevents relitigating later.
5. **Rules and requirements** the user stated that should apply going forward ("prefer open source", "risky PRs wait for me").
6. **Open questions**: anything raised and not answered, with who needs to answer.
7. **Work done**: files, artifacts, commands or PRs produced in the chat, with names or links.
8. **Next steps**: what was agreed to happen next, in order.

## Output

1. Show the summary in the reply, using the sections above (omit empty ones). Keep it scannable: short bullets, no restating the whole discussion.
2. If the current directory is a git repo (or has `docs/`), also save it as `docs/sessions/YYYY-MM-DD-<short-topic>.md`. Commit it on `main` only if the user asks; otherwise leave it as an uncommitted file and say where it is.
3. Offer the natural follow-ups, without doing them:
   - Turn the decisions into decision records and features with `/estack:catch-up` (it reads `docs/sessions/`).
   - Continue planning with `/estack:plan` if stages are open.

Summarize does not change `features.json`, `bugs.json`, `PROGRESS.md` or decision records.
