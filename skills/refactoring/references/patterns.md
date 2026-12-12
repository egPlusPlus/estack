# Refactoring patterns

One example per rule in `SKILL.md`, in TypeScript. The rules apply in any language.

## A finish line a command can measure

```json
{
  "id": "store-03",
  "kind": "refactor",
  "behavior": "Nothing outside src/store/ imports legacyStore: the no-restricted-imports rule reports 0 errors, and the existing tests pass unchanged",
  "verify": "npx eslint src --rule '{\"no-restricted-imports\": [\"error\", {\"paths\": [{\"name\": \"@/store/legacyStore\"}]}]}'"
}
```

When no lint rule fits, a count works, as long as it exits non-zero until the target is reached:

```bash
#!/usr/bin/env bash
# scripts/count-casts: fails while any `as` cast remains in src/api/.
set -euo pipefail
n=$(grep -rEn '\bas [A-Z][A-Za-z]+' src/api --include='*.ts' | grep -v '\bas const\b' | wc -l | tr -d ' ')
echo "as casts in src/api: $n"
[ "$n" -eq 0 ]
```

Avoid behaviors like "the pricing code is cleaner". No command can fail on it.

## Pin the behavior first

```ts
// Before touching formatInvoice, record what it does today, odd cases included.
// These pass now and must still pass after the refactor, unchanged.
describe("formatInvoice (current behavior)", () => {
  test("rounds half-cents up", () => {
    expect(formatInvoice({ totalCents: 1005, currency: "USD" })).toBe("$10.05");
  });
  test("prints zero as $0.00, not $0", () => {
    expect(formatInvoice({ totalCents: 0, currency: "USD" })).toBe("$0.00");
  });
  test("throws on an unknown currency", () => {
    expect(() => formatInvoice({ totalCents: 100, currency: "XYZ" })).toThrow(UnknownCurrencyError);
  });
});
```

If one of these looks like a bug, don't fix it here. Report it as a bug entry, and keep the test as it is until that entry fixes it.

For a CSS or layout refactor where the entry requires that nothing look different, the pins are screenshots. Pin the screens the refactor touches, in their main states, not every screen and state: the whole check has to fit the test budget, and a 20-minute visual suite costs more than the refactor saves. Write them in the entry that pins behavior, so the baseline images are merged on `main` before the refactor starts. The refactor must then leave every one identical. Where the entry doesn't require it, compare before and after by eye and say so in the PR:

```ts
// tests/visual/screens.spec.ts
import { test, expect } from "@playwright/test";

const screens = [
  { name: "session", path: "/session/demo" },
  { name: "notes", path: "/notes" },
  { name: "settings", path: "/settings" },
];

for (const { name, path } of screens) {
  for (const theme of ["light", "dark"] as const) {
    test(`${name} (${theme}) looks the same`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
      await page.goto(path);
      await expect(page).toHaveScreenshot(`${name}-${theme}.png`, { fullPage: true, maxDiffPixels: 0 });
    });
  }
}
```

Cover the states styles change, not just the first paint: hover and focus on the main controls, an empty list, a long list, an error message. Create the baseline (`npx playwright test --update-snapshots`) only in that pinning entry. On the refactor branch the images are read-only: updating one is a test change the reviewer rejects.

## Design for the end, deliver in steps

```ts
// The new requirement: invoices can now be in several currencies.
// Patching the old design adds a parameter to every function that touches money:
function addLine(totalCents: number, lineCents: number, currency?: string): number { /* ... */ }

// Designing as if currency had been there from the start: money carries its currency.
type Money = { readonly cents: number; readonly currency: Currency };
function add(a: Money, b: Money): Money { /* refuses to mix currencies */ }
```

Then deliver it in steps: introduce `Money`, move callers one module at a time, delete the bare-number functions.

## Subtract first

```ts
// Before moving pricing into its own module, delete what nothing uses:
export function legacyDiscount(...) { /* 0 callers: delete */ }
function price(order: Order, opts: { roundUp?: boolean } = {}) {
  // every caller passes roundUp: true, so the option goes and the true branch stays
}
if (order.lines.length > 0 && order.lines !== undefined) { /* the second check can't fail: delete it */ }
```

To find code nothing uses: `npx knip` or `npx ts-prune` for TypeScript, `vulture` for Python.

## A tool, not your hands

```ts
// scripts/codemods/use-money.ts: replaces addLine(a, b, cur) with add(money(a, cur), money(b, cur)).
// Safe to run twice: calls already rewritten don't match the pattern any more.
import { Project, SyntaxKind } from "ts-morph";

const project = new Project({ tsConfigFilePath: "tsconfig.json" });
const only = process.argv[2]; // optional path, to try it on one file first

for (const file of project.getSourceFiles(only ?? "src/**/*.ts")) {
  for (const call of file.getDescendantsOfKind(SyntaxKind.CallExpression)) {
    if (call.getExpression().getText() !== "addLine") continue;
    const [a, b, cur] = call.getArguments().map((arg) => arg.getText());
    call.replaceWithText(`add(money(${a}, ${cur}), money(${b}, ${cur}))`);
  }
  file.fixMissingImports();
}
await project.save();
```

Run it on the file you changed by hand (`npx tsx scripts/codemods/use-money.ts src/billing/invoice.ts`) and check the diff against your hand edit is empty. Then run it on everything.

## Every step ends green

```
refactor(store-03): add Money and money()                        ✓ checks pass
refactor(store-03): move src/billing to Money (codemod)          ✓
refactor(store-03): move src/checkout to Money (codemod)         ✓
refactor(store-03): delete addLine and the bare-number helpers   ✓
refactor(store-03): lint rule bans importing the old helpers     ✓
```

Each commit could be reverted on its own and leave a working app.

## Structure or behavior, never both

```diff
 // In a refactor commit, moving this function is fine:
-export function shippingFor(order: Order): Money { ... }   // in checkout.ts
+export function shippingFor(order: Order): Money { ... }   // in shipping.ts
 
 // Changing what it returns is not, even if it looks like a bug:
-  if (order.weightKg > 20) return money(1500, "USD");
+  if (order.weightKg >= 20) return money(1500, "USD");
```

Report "orders of exactly 20 kg get the cheaper rate" as a bug and leave the `>` alone.

## Move the callers, then delete the old code

```ts
// Avoid: the old API lives on as a wrapper, and new code keeps calling it.
/** @deprecated use add() */
export const addLine = (a: number, b: number, cur: Currency) => add(money(a, cur), money(b, cur)).cents;

// Write: the same PR moves every caller and deletes addLine.
// A leftover caller is then a compile error, not a quiet second way to do the same thing.
```

## Fewer layers, less state

```ts
// Avoid: three layers that only pass the call along.
class OrderService { get(id: OrderId) { return this.repo.get(id); } }
class OrderRepo { get(id: OrderId) { return this.db.find(id); } }
// ...and a total kept in sync by hand:
class Cart { lines: Line[] = []; total = 0; add(line: Line) { this.lines.push(line); this.total += line.cents; } }

// Write: call what does the work, and derive what can be derived.
const order = await db.orders.find(id);
const total = (lines: readonly Line[]) => lines.reduce((sum, l) => sum + l.cents, 0);
```

## Split big files by responsibility

**Find the seams.** Group the file's functions by what changes together, not by how long they are. Git shows which functions get changed in the same commits:

```bash
git log --format='%h %s' -L :priceOrder:src/orders.ts | grep -E '^[0-9a-f]{7,} '
git log --format='%h %s' -L :taxFor:src/orders.ts | grep -E '^[0-9a-f]{7,} '
```

Functions whose histories share commits belong together. For a 2,400-line `src/orders.ts`, that might give pricing (`priceOrder`, `applyTierDiscount` and their helpers), tax (`taxFor`, `taxRegion`), and storage (`saveOrder`, `cancelOrder`, `loadOrder`).

**Pin the public API first.** Types are covered by `tsc`, because callers stop compiling if one goes missing. Runtime exports need a test, written before the split, that passes before and after:

```ts
// test/orders-api.test.ts
import * as orders from "../src/orders";

test("orders keeps its public API", () => {
  expect(Object.keys(orders).sort()).toEqual([
    "applyTierDiscount", "cancelOrder", "loadOrder", "priceOrder", "saveOrder", "taxFor",
  ]);
});
```

**Write the finish line.** It combines four checks, so line count alone can't pass it:

```json
{
  "id": "orders-04",
  "kind": "refactor",
  "behavior": "src/orders.ts is split by responsibility into src/orders/: no file over 400 lines, no import cycles, the same public exports, and the existing tests pass unchanged",
  "verify": "npx eslint src/orders --rule '{\"max-lines\": [\"error\", {\"max\": 400, \"skipBlankLines\": true, \"skipComments\": true}]}' && npx madge --circular --extensions ts src/orders && npx tsc --noEmit && npx vitest run"
}
```

On `main` it fails, because `src/orders/` doesn't exist yet.

**Move the file, then split it.** Turn the file into a folder whose `index.ts` is the old file. With `moduleResolution` set to `bundler` or `node`, `import ... from "./orders"` resolves to the folder's `index.ts`, so no caller changes:

```bash
mkdir -p src/orders && git mv src/orders.ts src/orders/index.ts
```

With `nodenext`, callers write `"./orders.js"`, which has to become `"./orders/index.js"`. Let ts-morph move the file instead, since it rewrites every import that points at it:

```ts
// scripts/codemods/move-file.ts <from> <to>
import { Project } from "ts-morph";

const [from, to] = process.argv.slice(2);
const project = new Project({ tsConfigFilePath: "tsconfig.json" });
project.getSourceFileOrThrow(from).move(to); // updates every import of it
await project.save();
```

Then cut each group out of `index.ts` into its own file, unchanged, one commit per group, running `scripts/check --changed` after each. `index.ts` ends as the folder's public entry point. It exports only what code outside the folder uses, and its internal helpers stay private:

```ts
// src/orders/index.ts
export { priceOrder, applyTierDiscount } from "./pricing";
export { taxFor } from "./tax";
export { saveOrder, cancelOrder, loadOrder } from "./store";
export type { Order, OrderStatus } from "./types";
```

```
refactor(orders-04): pin the orders public API                    ✓
refactor(orders-04): move src/orders.ts to src/orders/index.ts    ✓
refactor(orders-04): move tax into src/orders/tax.ts              ✓
refactor(orders-04): move pricing into src/orders/pricing.ts      ✓
refactor(orders-04): move storage into src/orders/store.ts        ✓
refactor(orders-04): cap file size and ban cycles in src/orders   ✓
```

Keep the move separate from cleanup. If a moved function deserves a rewrite, that's a later commit or another entry, so the reviewer can check the move as a pure move (`git diff -M --color-moved` shows unchanged lines as moved).

**Lock it in:**

```js
// eslint.config.js
{
  files: ["src/orders/**/*.ts"],
  rules: { "max-lines": ["error", { max: 400, skipBlankLines: true, skipComments: true }] },
},
```

Add `npx madge --circular --extensions ts src` to `scripts/check`, or a `no-circular` rule in `dependency-cruiser`, so a cycle between the new files fails CI.

## Each feature owns its entry, not a line in a shared list

Use this only when the entry asks for it. Shared lists conflict when several builders append to them at once; one builder at a time removes the conflicts without any new code, and this pattern leaves a generator or discovery step the project then maintains.

The typical case is an Electron app's IPC. Every feature appends a channel name to `src/shared/ipc.ts`, a method to `preload.ts`, a handler registration to `main.ts`, and a line to the expected-channels list in a test. Any two features built in parallel conflict in all four files, however small those files are.

**Each feature declares its own channels:**

```ts
// src/features/notes/channels.ts: shared by main and renderer (names and input schemas only)
import { z } from "zod";
import { defineChannel } from "../../shared/channel";

export const channels = [
  defineChannel({ name: "notes:list", input: z.object({ sessionId: z.string() }) }),
  defineChannel({ name: "notes:delete", input: z.object({ noteId: z.string() }) }),
] as const;
```

```ts
// src/features/notes/handlers.ts: main process only
import { handlerFor } from "../../main/handler";
import { channels } from "./channels";

export const handlers = [
  handlerFor(channels[0], ({ sessionId }) => listNotes(sessionId)),
  handlerFor(channels[1], ({ noteId }) => deleteNote(noteId)),
];
```

**The shared list is generated, not hand-edited.** A script writes it from the feature folders. It runs in `scripts/check` and before the build, and the output is gitignored, so no branch ever edits it:

```ts
// scripts/gen-channels.ts
import { existsSync, mkdirSync, readdirSync, writeFileSync } from "node:fs";

const features = readdirSync("src/features")
  .filter((name) => existsSync(`src/features/${name}/channels.ts`))
  .sort();

const lines = [
  "// Generated by scripts/gen-channels.ts. Don't edit: add src/features/<name>/channels.ts.",
  ...features.map((name, i) => `import { channels as c${i} } from "../features/${name}/channels";`),
  `export const allChannels = [${features.map((_, i) => `...c${i}`).join(", ")}] as const;`,
];
mkdirSync("src/generated", { recursive: true });
writeFileSync("src/generated/channels.ts", lines.join("\n") + "\n");
```

(The handlers get the same treatment, with `handlers.ts`. If the list doesn't need literal types, a bundler's `import.meta.glob` can discover the modules with no script at all. A throwaway prototype can settle which one suits the build.)

**The shared files stop changing per feature.** preload exposes one typed `invoke` instead of one method per channel, main registers whatever the list holds, and the test derives its expectations:

```ts
// src/main/preload.ts: the same for every feature
contextBridge.exposeInMainWorld("api", {
  invoke: (name: ChannelName, input: unknown) => ipcRenderer.invoke(name, input),
});

// src/main/main.ts
for (const h of allHandlers) ipcMain.handle(h.name, (_event, raw) => h.handle(h.input.parse(raw)));

// tests/unit/ipcHandlers.test.ts: no hand-kept list
test("every channel has exactly one handler", () => {
  expect(allHandlers.map((h) => h.name).sort()).toEqual(allChannels.map((c) => c.name).sort());
});
```

**The finish line is that adding a feature edits no shared file.** Count the feature-specific channel names left outside `src/features/`. The target is 0:

```bash
#!/usr/bin/env bash
# scripts/count-shared-channels: fails while a shared file still names a feature's channel.
set -euo pipefail
n=$( (grep -rEhn "['\"][a-z]+:[a-zA-Z-]+['\"]" src/shared src/main/preload.ts src/main/main.ts tests/unit/ipcHandlers.test.ts || true) | wc -l | tr -d ' ')
echo "feature channel names in shared files: $n"
[ "$n" -eq 0 ]
```

The same move works for any list every feature appends to:
- **Routes:** each feature exports its routes.
- **Database migrations:** one file per migration, numbered by timestamp, never appended to one big file.
- **Global CSS:** each component gets its own stylesheet (CSS modules or a colocated `.css` file), and `globals.css` keeps only tokens and the reset.

## Data instead of branches

```ts
// Avoid: every new carrier adds another branch, in several files.
function trackingUrl(carrier: string, code: string) {
  if (carrier === "ups") return `https://ups.com/track?num=${code}`;
  if (carrier === "fedex") return `https://fedex.com/fedextrack/?trknbr=${code}`;
  if (carrier === "dhl") return `https://dhl.com/track?id=${code}`;
  throw new Error("unknown carrier");
}

// Write: one table, and the type rejects an unknown carrier.
const CARRIERS = {
  ups: { name: "UPS", track: (code: string) => `https://ups.com/track?num=${code}` },
  fedex: { name: "FedEx", track: (code: string) => `https://fedex.com/fedextrack/?trknbr=${code}` },
  dhl: { name: "DHL", track: (code: string) => `https://dhl.com/track?id=${code}` },
} as const satisfies Record<string, { name: string; track: (code: string) => string }>;
type Carrier = keyof typeof CARRIERS;
```

## One decision, one place

```ts
// Avoid: the same rule decided in three files, sure to drift apart.
if (user.plan === "pro" || user.plan === "team") showExport();   // ui/Toolbar.tsx
if (user.plan !== "free") allowExport();                          // api/export.ts
const canExport = ["pro", "team"].includes(plan);                 // jobs/nightly.ts

// Write: decide once, pass the answer.
export const canExport = (plan: Plan): boolean => plan !== "free";
```

## Lock it in

```js
// eslint.config.js: once the refactor lands, the old shape fails the build.
export default [
  {
    files: ["src/**/*.ts"],
    ignores: ["src/store/**"],
    rules: {
      "no-restricted-imports": ["error", {
        paths: [{ name: "@/store/legacyStore", message: "Use the store/ module (store-03)." }],
      }],
      "@typescript-eslint/consistent-type-assertions": ["error", { assertionStyle: "never" }],
      "@typescript-eslint/no-explicit-any": "error",
    },
  },
];
```

For import boundaries between whole folders, `dependency-cruiser` or `eslint-plugin-boundaries` state them once for the repo.

## Tests assert behavior

```ts
// Delete: it only checks which private helper ran, and breaks on any restructuring.
test("price calls applyTierDiscount", () => {
  const spy = vi.spyOn(pricing, "applyTierDiscount");
  price(order, customer);
  expect(spy).toHaveBeenCalled();
});

// Keep (or write): it checks what a caller sees, and survives any restructuring.
test("wholesale customers pay 15% less", () => {
  expect(price(order100, wholesaleCustomer)).toEqual(money(8500, "USD"));
});
```

The PR lists each deleted test and why: "only asserted that `applyTierDiscount` was called; covered by 'wholesale customers pay 15% less'".

## No drive-bys

```
PR: refactor(store-03): move billing to Money

Noticed, not changed (for the main session to file):
- shippingFor gives the cheaper rate at exactly 20 kg (bug?)
- src/reports/ formats money with toFixed(2) and its own currency symbol (refactor candidate)
```
