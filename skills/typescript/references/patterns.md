# TypeScript patterns

One example per rule in `SKILL.md`. Each shows the shape to avoid and the shape to write.

## One shape per state

```ts
// Avoid: nothing stops { loading: false } with neither invoice nor error.
type InvoiceView = { loading: boolean; invoice?: Invoice; error?: string };

// Write: each state carries exactly what it needs.
type InvoiceView =
  | { kind: "loading" }
  | { kind: "loaded"; invoice: Invoice }
  | { kind: "failed"; error: string };
```

## Distinct types for distinct ids

```ts
type OrderId = string & { readonly __brand: "OrderId" };
type CustomerId = string & { readonly __brand: "CustomerId" };

const ORDER_ID = /^ord_[a-z0-9]{12}$/;

function isOrderId(value: string): value is OrderId {
  return ORDER_ID.test(value);
}

function toOrderId(value: string): OrderId {
  if (!isOrderId(value)) throw new InvalidIdError("OrderId", value);
  return value;
}

// refund(customerId, orderId) now fails to compile instead of refunding the wrong thing.
function refund(orderId: OrderId, by: CustomerId): Promise<void> { /* ... */ }
```

The brand comes from `toOrderId` or `isOrderId`, never from `"ord_123" as OrderId`.

## Build it so it can't be wrong

```ts
// Avoid: every caller has to remember the length check.
function primaryContact(contacts: Contact[]): Contact {
  if (contacts.length === 0) throw new Error("no contacts");
  return contacts[0]!;
}

// Write: an empty list can't be passed in.
type AtLeastOne<T> = [T, ...T[]];

function primaryContact(contacts: AtLeastOne<Contact>): Contact {
  return contacts[0];
}
```

```ts
// Avoid: end can be before start.
type Booking = { start: Date; end: Date };

// Write: a length can't be negative if it's built from a positive count.
type Minutes = number & { readonly __brand: "Minutes" };
type Booking = { start: Date; length: Minutes };
```

## Don't over-tighten

```ts
// Fine as a plain array: summing an empty list is 0, so nothing breaks.
function total(lines: LineItem[]): Cents {
  return lines.reduce((sum, line) => addCents(sum, line.amount), zeroCents);
}

// Tighten only where the plain type forces a `!` or a throw, as in primaryContact above.
```

## Derive, don't redeclare

```ts
const CreateOrder = z.object({
  customerId: z.string(),
  lines: z.array(LineItemSchema).min(1),
});
type CreateOrder = z.infer<typeof CreateOrder>;

type OrderSummary = Pick<Order, "id" | "status" | "total">;
type ShippingQuote = Awaited<ReturnType<typeof quoteShipping>>;
```

## Outside data is `unknown`

```ts
// Avoid: `any` turns off checking for everything it touches.
const body: any = await request.json();

// Write: nothing can be read until it's parsed.
const body: unknown = await request.json();
const order = CreateOrder.parse(body);
```

## Parse once, then trust

```ts
// At the edge: the only place that sees raw input.
export async function handleCreateOrder(request: Request): Promise<Response> {
  const parsed = CreateOrder.safeParse(await request.json());
  if (!parsed.success) return badRequest(parsed.error);
  const order = await createOrder(parsed.data);
  return json(order, { status: 201 });
}

// Inside: takes the domain type and never re-checks it.
async function createOrder(input: CreateOrder): Promise<Order> { /* ... */ }
```

## Schema before hand-written guard

```ts
// Avoid: a guard that grows a line for every field, and drifts from the type.
function isAddress(x: unknown): x is Address {
  return typeof x === "object" && x !== null && "street" in x && "city" in x;
}

// Write: one source for both the check and the type.
const Address = z.object({ street: z.string(), city: z.string(), postcode: z.string() });
type Address = z.infer<typeof Address>;
```

## Logic stays pure

```ts
// The decision is a plain function: easy to test with no server running.
export function discountFor(order: Order, customer: Customer): Cents {
  if (customer.tier === "wholesale") return percentOf(order.total, 15);
  return zeroCents;
}

// The handler only wires things together.
app.post("/orders/:id/price", async (req, res) => {
  const order = await orders.get(toOrderId(req.params.id));
  const customer = await customers.get(order.customerId);
  res.json({ discount: discountFor(order, customer) });
});
```

## No `as`

```ts
// Avoid: compiles, then crashes on the first bad row.
const settings = JSON.parse(raw) as Settings;

// Write: the type is earned by checking.
const settings = Settings.parse(JSON.parse(raw));
```

```ts
// `satisfies` checks the object but keeps the exact literal types.
const routes = {
  home: "/",
  orders: "/orders",
} satisfies Record<string, `/${string}`>;
// routes.orders is "/orders", not string.
```

## Narrowing, best first

```ts
function label(view: InvoiceView): string {
  switch (view.kind) {               // 1. switch on the tag
    case "loading": return "Loading…";
    case "loaded": return view.invoice.number;
    case "failed": return view.error;
  }
}

if ("refundedAt" in payment) { /* 2. `in` */ }
if (value instanceof Date) { /* 3. typeof / instanceof */ }
if (isOrderId(value)) { /* 4. a guard that checks */ }
```

## Guards must check

```ts
// Avoid: the name promises a check that never happens.
function isPaidInvoice(invoice: Invoice): invoice is PaidInvoice {
  return true;
}

// Write: verify the thing the name claims.
function isPaidInvoice(invoice: Invoice): invoice is PaidInvoice {
  return invoice.status === "paid" && invoice.paidAt !== null;
}
```

## Handle every case

```ts
function statusColor(status: OrderStatus): Color {
  switch (status) {
    case "open": return "blue";
    case "shipped": return "green";
    case "cancelled": return "grey";
    default: {
      const unhandled: never = status; // adding "returned" breaks the build here
      throw new Error(`Unhandled status: ${String(unhandled)}`);
    }
  }
}
```

## Named arguments

```ts
// Avoid: which boolean is which?
sendReceipt(order, true, false, "en");

// Write: the call explains itself.
sendReceipt({ order, includePdf: true, copyToAccountant: false, locale: "en" });
```

## Run the real thing

```ts
// Avoid: a mock that agrees with whatever the code does.
vi.mock("./db", () => ({ saveOrder: vi.fn().mockResolvedValue(undefined) }));

// Write: a real database for the test, thrown away afterwards.
const db = await startTestDatabase();
afterEach(() => db.reset());

test("a created order can be read back", async () => {
  const id = await createOrder(db, sampleOrder);
  expect(await getOrder(db, id)).toMatchObject({ status: "open", total: 4200 });
});
```

## Structured logs

```ts
// Avoid: a line nobody can search or join to a trace.
console.log("payment failed", err);

// Write: fields a log query can filter on, plus the ids that lead to the trace.
log.error("payment.failed", { orderId, provider: "stripe", code: err.code });
```
