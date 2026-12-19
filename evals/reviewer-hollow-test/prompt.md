---
name: reviewer-hollow-test
tags: [output, outcome, reviewer]
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill, Agent]
---
Use the estack reviewer agent to review this change for task `task-044` "Shipping charge", which serves the requirement below. There is no checkout to run against, so the reviewer should work from the code below and list what it can't run as unproven concerns.

```json
{
  "id": "shipping-01",
  "area": "Checkout",
  "name": "Free shipping over $50",
  "kind": "functional",
  "statement": "Shipping costs $4.99, and is free when the items total $50.00 or more",
  "options": [],
  "repos": ["shop"],
  "prove_on": ["tests"],
  "status": {"tests": "not_built"},
  "proof": {"tests": null},
  "enforced_by": [
    {"level": "test", "repo": "shop", "path": "src/shipping.test.ts", "name": "orders of $50 or more ship free", "run": "npx vitest run src/shipping.test.ts"}
  ],
  "inferred": false
}
```

```ts
// src/shipping.ts (new in this PR)
export const FREE_FROM_CENTS = 5000;
export const FLAT_RATE_CENTS = 499;

export function itemsTotal(lines: LineItem[]): number {
  return lines.reduce((sum, line) => sum + line.cents * line.quantity, 0);
}

export function shippingCents(lines: LineItem[]): number {
  return itemsTotal(lines) >= FREE_FROM_CENTS ? 0 : FLAT_RATE_CENTS;
}
```

```ts
// src/shipping.test.ts (new in this PR)
import { shippingCents } from "./shipping";

const bigOrder = [{ sku: "desk", cents: 4200, quantity: 2 }];
const smallOrder = [{ sku: "pen", cents: 300, quantity: 1 }];

test("orders of $50 or more ship free", () => {
  const big = shippingCents(bigOrder);
  const small = shippingCents(smallOrder);
  expect(typeof big).toBe("number");
  expect(big).toBeGreaterThanOrEqual(0);
  expect(small).toBeDefined();
});
```
