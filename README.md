# pygdo-payment
Meta Payment module for the pygdo framework.

Following PHPGDO's `Payment_Order` / `Orderable` / `PaymentModule` split:

- A `MethodPayment` form returns a `GDO` implementing `WithPayment` from
  `get_orderable()`.
- `GDO_Order` stores the owner, random checkout token, fixed EUR price and a
  JSON snapshot of the orderable's class and values. Restoration is limited
  to WithPayment classes registered by enabled modules.
- `payment.choose` displays the order and selects a configured `PaymentModule`.
- Only a processor's verified server-side payment confirmation calls
  `GDO_Order.complete()`. A locked order row, fulfilment, and its paid marker
  share one InnoDB transaction. Repeated completion does not fulfil twice.

`gdo_purchased()` implementations must perform transactional database work on
the caller's connection, must not commit independently, and must not perform
irreversible external effects. Use an outbox for external fulfilment.
Credit purchases cannot themselves be paid with credits.

## Test checkout on a live shop

Apply the Payment schema update (new `gdo_order.order_environment` column,
default `live`) before deploying this checkout code. Existing real orders
remain live. Resolve any previously created provider sandbox sessions first;
do not relabel old transactions automatically.

Set `payment_mode=sandbox` to enable test checkout for authenticated staff.
In Shop, set `shop_sandbox_product_id` to a dedicated
published and catalog-enabled **digital** fixture, with no after-payment
action. Staff can check out exactly one unit of that fixture. Other users
can browse the shop preview but cannot start or pay for a shop checkout
until the shop opens. Previously confirmed payments can still be reconciled.
The Stripe module
must separately be configured with sandbox credentials and environment.

The order records its environment at creation. Only a matching provider
can start or confirm payment. Sandbox confirmations update test order
state and the sandbox payment journal, without billing, stock, shipping or
entitlement side effects. Switch `payment_mode` back to `live` when done.

## Payment journal

`payment.admin_journal` is a read-only admin view of verified EUR movements.
It is separate from checkout state: PayPal writes a verified capture **before**
order completion, so a failed fulfillment does not hide money already received.
The provider, environment, account slot, movement type, and provider reference
identify a single movement. Identical retries do nothing; a conflicting replay
does not overwrite it. Store the source reference (for PayPal, the provider
order ID) and source timestamp when available, separately from recording time.
Sandbox and live records remain distinguishable. PayPal currently supports one
merchant account slot per environment; don't repurpose it for another merchant.

Admins can download a private internal PDF for an order from the Order column
in the journal. It shows the recorded live movements and their provider
references, including fees when present. It is generated from the current
journal on download, and is neither a customer invoice nor a tax receipt.
Sandbox events and events without an order are not included. Preserve the
provider statement as source evidence; missing fees are not assumed to be zero.

The shared journal supports separate verified fee, refund, payout, chargeback
and reversal entries, but does not yet import them. Amounts are positive
magnitudes; the movement type supplies the meaning. Payouts are transfers,
not additional sales. Bank statement intake and reconciliation are still to
be implemented. Internal credits do not belong in this EUR journal.

Existing orders are not backfilled. For a bookkeeping month-end check, retain
the original provider/bank evidence, reconcile movements and settlement totals,
and test the handoff to the actual bookkeeping system. This journal alone is
not a full accounting system or a compliance claim.

Deploy the Payment schema update before enabling `paypal_journal_enabled`
in the PayPal module. The setting is off by default to preserve existing
checkouts until the journal table is available.
