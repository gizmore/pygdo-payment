from gdo.core.GDO_User import GDO_User


class WithPayment():

    def gdo_price(self, GDO_User) -> float:
        raise NotImplementedError()

    def gdo_with_credits(self, GDO_User) -> bool:
        return True

    async def gdo_purchased(self, GDO_User) -> bool:
        raise NotImplementedError()

