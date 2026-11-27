---
name: frontend-design
description: >
  This skill should be used when the user runs /estack:frontend-design, or asks to
  "create a design system", "design library", "pick a style", "show me style options",
  "update the colors/fonts/spacing", or "show the current design" for the project's front end.
  Creates the design library if missing, updates it, or shows it, and requires the user's
  sign-off on a style before any UI feature is built.
metadata:
  version: "0.4.0"
---

# eStack frontend design

Shared files live in the plugin's `shared/` folder, two levels up from this skill's directory. Read `shared/conventions.md` and the walkthrough for each front end in `docs/ARCHITECTURE.md` (`shared/frontend-web.md`, `shared/frontend-mac.md`).

If `docs/ARCHITECTURE.md` lists no front end, say so and stop.

Pick the mode from the request:
- **Create**: no approved style exists in `docs/decisions/` (no record titled "Visual style").
- **Update**: the user wants to change something in an approved style.
- **Show**: the user wants to see the current design.

## Create

1. **Gather input** in one round: who the users are, the feel they want (calm, dense, playful, professional), apps or sites they like and why, brand colors or logo if any, accessibility needs. Use the plan's users and problem as context.
2. **Prototype several directions** (three by default, or as many as the user asks). Start one `prototyper` subagent per direction, in parallel. Each builds the same two or three representative screens from the feature list (e.g. the main screen and a form), differing in palette, typography, density and layout.
   - Web: real HTML/CSS prototypes using the chosen framework or plain HTML, which the user can open and click.
   - Mac: SwiftUI views with Xcode previews, rendered to screenshots. Follow Apple's Human Interface Guidelines; vary accent color, density, type and layout, not standard controls. Do not mock Mac apps in HTML.
   - Check contrast (WCAG AA) and dark mode in each.
3. **Show the prototypes** with a one-line description of each direction and what it suits. Let the user mix ("A's colors with C's density") and iterate.
4. **Sign-off gate.** Do not continue until the user explicitly approves one direction. Then write a decision record titled "Visual style" containing the chosen direction, the user's reasons, and screenshots saved under `docs/design/`.
5. **Build the design library** on a branch, per the walkthrough:
   - Web: design tokens as CSS variables (color, type scale, spacing, radius, shadow), mapped into the styling choice (Tailwind config, component library theme), base components (button, input, card, layout), and Storybook stories for each.
   - Mac: asset-catalog colors with light/dark variants, a `DesignSystem` module with styles, modifiers and spacing constants, and previews for each component.
6. Add tests where they're deterministic (e.g. contrast checks on token pairs, snapshot tests if the project uses them). Open a PR, run the reviewer, merge when green (not risky).

## Update

1. Show what will change and which screens it affects.
2. For anything beyond a small tweak, prototype the change (before/after) and get sign-off.
3. Supersede the "Visual style" decision record with a new one, update the library on a branch, and merge via PR.

## Show

Summarize the approved style (colors, type, spacing, components) and show the screenshots from `docs/design/` or current Storybook / preview screenshots. Changes nothing.

## Gate for UI features

`build-feature` and `fix` check for an accepted "Visual style" decision record before working on anything with `touches_ui: true`. If none exists, they stop and point the user here.
