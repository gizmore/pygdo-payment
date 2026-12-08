from gdo.core.GDO_User import GDO_User


class WithPayment():

    def gdo_can_purchase(self, user: GDO_User) -> bool:
        return True

    def gdo_price(self, user: GDO_User) -> float:
        raise NotImplementedError

    def gdo_allow_credits(self, user: GDO_User) -> bool:
        return True

    def gdo_needs_shipping(self, order) -> bool:
        """Non-physical purchases need no shipment unless explicitly overridden."""
        return False

    async def gdo_purchased(self, user: GDO_User) -> bool:
        raise NotImplementedError

    async def gdo_capture(self, user: GDO_User, order, capture_id, processor):
        """Handle a verified capture inside the order transaction.

        Existing purchases retain their gdo_purchased callback. An orderable
        that has recorded a capture for manual resolution may return the
        explicit sentinel 'needs_review'.
        """
        return await self.gdo_purchased(user)

    def gdo_payment_title(self) -> str:
        return type(self).__name__

    def gdo_payment_description(self, user: GDO_User, order) -> str | None:
        """Optional plain-text order details for the payment review page."""
        return None

    def gdo_payment_available(self, user: GDO_User, order) -> bool:
        """Whether a new provider payment may be initiated for this order."""
        return True

    def gdo_payment_is_paused(self, user: GDO_User, order) -> bool:
        """Whether to prevent new payment attempts without blocking reconciliation."""
        return False

    def gdo_release_payment_hold(self, order) -> bool:
        """Release a terminal unpaid orderable's hold inside the order transaction."""
        return False
