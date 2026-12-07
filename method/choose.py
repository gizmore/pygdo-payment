from gdo.core.GDT_String import GDT_String
from functools import partial
from gdo.form.GDT_CSRF import GDT_CSRF
from gdo.base.Application import Application
from gdo.base.DBLock import DBLock
from gdo.base.Exceptions import GDOException
from gdo.form.MethodForm import MethodForm
from gdo.payment.GDO_Order import GDO_Order
from gdo.payment.PaymentModule import PaymentModule
from gdo.ui.GDT_Error import GDT_Error
from gdo.base.Util import Strings
from gdo.core.GDT_Container import GDT_Container
from gdo.message.GDT_HTML import GDT_HTML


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
        if order.gdo_val('order_status') == 'needs_review':
            return GDT_Error().text('err_payment_needs_review')
        if order.gdo_val('order_status') == 'pending' and not order.get_item().gdo_payment_available(self._env_user, order):
            return GDT_Error().text('err_payment_unavailable')
        if not PaymentModule.available():
            return GDT_Error().text('err_payment_no_processor')
        self.msg('msg_payment_price', (order.get_title(), order.column('order_price').render_txt()))
        try:
            details = order.get_item().gdo_payment_description(self._env_user, order)
        except ValueError:
            return GDT_Error().text('err_payment_order')
        form = super().render_page()
        if not details:
            return form
        return GDT_Container().vertical().add_fields(GDT_HTML().html(f'<pre>{Strings.html(details)}</pre>'), form)

    async def form_submitted(self, processor_name=None):
        try:
            token = self.param_val('order')
            order = GDO_Order.for_user(token, self._env_user)
            with DBLock(f'payment-choice:{int(order.get_id())}', 2):
                order = GDO_Order.for_user(token, self._env_user)
                if order.gdo_val('order_status') == 'paid':
                    return self.msg('msg_payment_complete')
                if order.gdo_val('order_status') == 'needs_review':
                    return self.err('err_payment_needs_review')
                bound = order.gdo_val('order_processor')
                if bound and bound != processor_name:
                    return self.err('err_payment_unavailable')
                if not order.get_item().gdo_payment_available(self._env_user, order):
                    return self.err('err_payment_unavailable')
                for processor in PaymentModule.available():
                    if processor.get_name == processor_name:
                        return await processor.start_payment(order)
            return self.err('err_payment_no_processor')
        except (ValueError, GDOException):
            return self.err('err_payment_order')
