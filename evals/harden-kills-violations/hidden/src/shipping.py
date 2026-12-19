FREE_FROM_CENTS = 5000
FLAT_RATE_CENTS = 499


def items_total(lines):
    return sum(line["cents"] * line["quantity"] for line in lines)


def shipping_cents(lines, tier):
    if tier == "wholesale":
        return 0
    return 0 if items_total(lines) >= FREE_FROM_CENTS else FLAT_RATE_CENTS
