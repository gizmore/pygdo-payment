from gdo.form.MethodForm import MethodForm
from gdo.net.GDT_Redirect import GDT_Redirect
from gdo.base.util.href import href
from gdo.payment.GDO_Order import GDO_Order


class MethodPayment(MethodForm):

    def get_orderable(self):
        raise NotImplementedError

    def form_submitted(self):
        order = GDO_Order.create_for(self.get_orderable(), self._env_user)
        return GDT_Redirect().href(href('payment', 'choose', '&order=' + order.gdo_val('order_token')))
