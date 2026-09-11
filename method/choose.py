from gdo.core.GDT_String import GDT_String
from functools import partial
from gdo.form.GDT_CSRF import GDT_CSRF
from gdo.base.Application import Application
from gdo.form.MethodForm import MethodForm
from gdo.payment.GDO_Order import GDO_Order
from gdo.payment.PaymentModule import PaymentModule
from gdo.ui.GDT_Error import GDT_Error


class choose(MethodForm):

    def gdo_transactional(self):
        # Do not hold a database transaction during the remote API request.
        return False

    def gdo_parameters(self):
        return [GDT_String('order').maxlen(64).not_null()]

    def gdo_create_form(self, form):
        if Application.IS_HTTP:
            form.add_field(GDT_CSRF())
        for processor in PaymentModule.available():
            form.actions().add_field(processor.make_payment_button().calling(partial(self.form_submitted, processor.get_name)))

    def render_page(self):
        try:
            order = GDO_Order.for_user(self.param_val('order'), self._env_user)
        except ValueError:
            return GDT_Error().text('err_payment_order')
        if not PaymentModule.available():
            return GDT_Error().text('err_payment_no_processor')
        self.msg('msg_payment_price', (order.get_item().gdo_payment_title(), order.column('order_price').render_txt()))
        return super().render_page()

    async def form_submitted(self, processor_name=None):
        try:
            order = GDO_Order.for_user(self.param_val('order'), self._env_user)
            if order.gdo_val('order_status') == 'paid':
                return self.msg('msg_payment_complete')
            for processor in PaymentModule.available():
                if processor.get_name == processor_name:
                    return await processor.start_payment(order)
            return self.err('err_payment_no_processor')
        except ValueError:
            return self.err('err_payment_order')
