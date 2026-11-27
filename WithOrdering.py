from gdo.payment.WithPayment import WithPayment


class WithOrdering(WithPayment):
    """A purchasable collection that can describe its order-line snapshots."""

    def gdo_order_items(self, user):
        """Return server-derived item snapshots for the purchaser."""
        raise NotImplementedError
