from gdo.base.GDO_Module import GDO_Module


class module_payment(GDO_Module):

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
        return ['form', 'table']

    def gdo_classes(self):
        from gdo.payment.GDO_Order import GDO_Order
        return [GDO_Order]
