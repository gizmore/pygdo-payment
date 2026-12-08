from gdo.base.GDO_Module import GDO_Module
from gdo.base.ModuleLoader import ModuleLoader


class PaymentModule(GDO_Module):
    """Base for checkout processors, mirroring PHPGDO's PaymentModule."""

    @classmethod
    def available(cls):
        return [m for m in ModuleLoader.instance().enabled()
                if isinstance(m, cls) and m.is_configured()]

    def is_configured(self) -> bool:
        return False

    def payment_environment(self):
        return 'live'

    def supports_order(self, order):
        return self.payment_environment() == order.payment_environment()

    def payment_image(self):
        from gdo.ui.GDT_Image import GDT_Image
        return GDT_Image('payment_image').href(self.www_path('img/payment.svg')).alternate_raw('').width('48').height('32')

    def make_payment_button(self):
        from gdo.ui.GDT_ImageButton import GDT_ImageButton
        return GDT_ImageButton('pay_' + self.get_name).text('module_' + self.get_name, escaped=True).image(self.payment_image()).attr('class', 'gdt-image-button btn btn-primary')

    async def start_payment(self, order):
        raise NotImplementedError
