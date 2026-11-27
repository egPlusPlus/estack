# Front end walkthrough: web

Used by plan (to decide), start (to set up), and frontend-design (to build the design library).

## Decisions to walk through

For each: give options, a recommended default with a one-line reason, then ask the user what they prefer and why.

1. **Rendering approach**
   - Server-rendered pages with light interactivity (htmx, Alpine, or the backend framework's templates). Least JavaScript, fewest moving parts. Good default for CRUD apps, dashboards, internal tools.
   - Full-stack framework (Next.js, SvelteKit, Nuxt, Remix). Rich UI with one codebase. Good for highly interactive products.
   - Separate single-page app (React, Vue, Svelte with Vite) talking to an API. Most flexible, most pieces. Good when the same API also serves native apps.
2. **Framework** within that approach. Ask what the user knows and enjoys; recommend the most widely used option they're comfortable with.
3. **Styling**: plain CSS with variables, Tailwind, or a component library (shadcn/ui, Radix, Headless UI). The design tokens from frontend-design map onto whichever is chosen.
4. **Language**: TypeScript by default for anything beyond a few pages.

Experiment-settled questions (prototype, don't ask): bundle size of a candidate framework, whether a component library supports a needed widget, rendering performance of a heavy list.

## How it runs

- Runs in Docker alongside the backend (Compose service), behind Caddy or Traefik for local HTTPS.
- If a full-stack framework is chosen, the web app may be the backend too; record that in the architecture.

## Tooling start sets up

| Check | Tool (pick per framework) |
|---|---|
| Unit | Vitest (or Jest) |
| End-to-end | Playwright |
| Lint | ESLint (or Biome) |
| Types | `tsc --noEmit` |
| Component browsing | Storybook |
| Format | Prettier (or Biome) |

## Telemetry

- OpenTelemetry Web SDK for traces in the browser (page loads, fetch calls), exporting to the Collector over OTLP/HTTP, with CORS allowed from the dev origin.
- Propagate W3C `traceparent` headers on API calls so a browser action links to backend spans.
- Server-side code uses the language's OpenTelemetry SDK like any backend.

## Walking skeleton contribution

One page with one button that calls the API, which writes to the database and returns. The smoke test (Playwright) clicks it and asserts the result; the trace in Tempo shows browser → API → database.
