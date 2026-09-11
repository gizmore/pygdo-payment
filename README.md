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
