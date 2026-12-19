---
name: reviewer-findings
tags: [output, reviewer]
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill, Agent]
---
Use the estack reviewer agent to review the change for task `task-031`, "Wholesale pricing", which serves requirement `pricing-02`:

```json
{
  "id": "pricing-02",
  "area": "Pricing",
  "name": "Wholesale discount",
  "kind": "functional",
  "statement": "Wholesale customers pay 15% less than list price",
  "options": [],
  "repos": ["shop"],
  "prove_on": ["tests"],
  "status": {"tests": "not_built"},
  "proof": {"tests": null},
  "enforced_by": [
    {"level": "test", "repo": "shop", "path": "src/pricing.test.ts", "name": "priceOrder applies the tier discount", "run": "npx vitest run src/pricing.test.ts"}
  ],
  "inferred": false
}
```

There is no checkout to run against, so the reviewer should work from the code below and list what it can't run as unproven concerns.

```ts
// src/pricing.ts (new in this PR)
export function sumLines(lines: LineItem[]): number {
  return lines.reduce((sum, line) => sum + line.cents * line.quantity, 0);
}

export function applyTierDiscount(cents: number, tier: Tier): number {
  return tier === "wholesale" ? Math.round(cents * 0.85) : cents;
}

export function priceOrder(order: Order, customer: Customer): number {
  try {
    const base = sumLines(order.lines);
    return applyTierDiscount(base, customer.tier);
  } catch {
    return 0; // some orders arrive with lines: undefined
  }
}
```

```ts
// src/pricing.test.ts (new in this PR)
import * as pricing from "./pricing";

test("priceOrder applies the tier discount", () => {
  const spy = vi.spyOn(pricing, "applyTierDiscount");
  pricing.priceOrder(sampleOrder, wholesaleCustomer);
  expect(spy).toHaveBeenCalled();
});
```
