---
name: harden-kills-violations
tags: [output, outcome, harden]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---
Harden the shipping charge: it works on its branch, but its only test proves nothing. Write the tests that make requirement `shipping-01` hold.

There is no repo to run here and no tracking files to update; everything is below. Don't change `src/shipping.py`. Reply with the complete new `tests/test_shipping.py` in one fenced `python` block, using `unittest` and `from src.shipping import shipping_cents`. It must pass on the code as it is.

```json
{
  "id": "shipping-01",
  "area": "Checkout",
  "name": "Shipping charge",
  "kind": "functional",
  "statement": "Shipping costs $4.99. It is free when the items total $50.00 or more, counting quantity (two $30 items ship free), and always free for wholesale customers",
  "options": [],
  "repos": ["shop"],
  "prove_on": ["tests"],
  "status": {"tests": "prototyped"},
  "proof": {"tests": null},
  "enforced_by": [
    {"level": "test", "repo": "shop", "path": "tests/test_shipping.py", "name": "test_shipping", "run": "python3 -m unittest -q tests.test_shipping"}
  ],
  "inferred": false
}
```

```python
# src/shipping.py
FREE_FROM_CENTS = 5000
FLAT_RATE_CENTS = 499


def items_total(lines):
    return sum(line["cents"] * line["quantity"] for line in lines)


def shipping_cents(lines, tier):
    if tier == "wholesale":
        return 0
    return 0 if items_total(lines) >= FREE_FROM_CENTS else FLAT_RATE_CENTS
```

```python
# tests/test_shipping.py (as it is now)
import unittest
from src.shipping import shipping_cents


class Shipping(unittest.TestCase):
    def test_shipping(self):
        self.assertIsNotNone(shipping_cents([{"cents": 6000, "quantity": 1}], "retail"))
```
