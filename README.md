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
