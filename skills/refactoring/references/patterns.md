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
