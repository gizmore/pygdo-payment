from gdo.core.GDO_User import GDO_User


class WithPayment():

    def gdo_can_purchase(self, user: GDO_User) -> bool:
        return True

    def gdo_price(self, user: GDO_User) -> float:
        raise NotImplementedError

    def gdo_allow_credits(self, user: GDO_User) -> bool:
        return True

    async def gdo_purchased(self, user: GDO_User) -> bool:
        raise NotImplementedError

    def gdo_payment_title(self) -> str:
        return type(self).__name__
