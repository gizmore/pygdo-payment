from gdo.base.GDO_Module import GDO_Module
from gdo.core.GDT_Enum import GDT_Enum


class module_payment(GDO_Module):

    def gdo_module_config(self):
        return [
            GDT_Enum('payment_mode').choices({'live': 'Live', 'sandbox': 'Sandbox for staff'})
            .not_null().initial('live'),
        ]

    def sandbox_enabled(self):
        return self.get_config_val('payment_mode') == 'sandbox'

    def checkout_environment(self, user):
        """Only authenticated staff enter the test checkout when it is enabled."""
        return ('sandbox' if self.sandbox_enabled() and user is not None
                and user.is_authenticated() and not user.is_system() and user.is_staff()
                else 'live')

    def gdo_admin_links(self):
        from gdo.ui.GDT_Link import GDT_Link
        return [GDT_Link('payment_journal').href(self.href('admin_journal')).text('mt_payment_admin_journal')]

    def gdo_init_sidebar(self, page):
        from gdo.core.GDO_User import GDO_User
        from gdo.ui.GDT_Link import GDT_Link
        user = GDO_User.current()
        if user.is_user():
            page._right_bar.add_field(
                GDT_Link('orders').href(self.href('orders')).text('link_payment_orders')
            )
        if user.is_admin():
            page._right_bar.add_field(
                GDT_Link('admin_orders').href(self.href('admin_orders')).text('link_payment_admin_orders')
            )

    def gdo_dependencies(self):
        return ['form', 'table', 'pdf']

    def gdo_classes(self):
        from gdo.payment.GDO_Order import GDO_Order
        from gdo.payment.GDO_PaymentJournal import GDO_PaymentJournal
        return [GDO_Order, GDO_PaymentJournal]
