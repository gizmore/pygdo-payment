from gdo.payment.method.orders import orders


class admin_orders(orders):
    """Administrative overview with purchaser and saved English order title."""

    def gdo_user_permission(self) -> str | None:
        return 'admin'

    def gdo_table_headers(self):
        return [self.gdo_table().column(name) for name in (
            'order_id', 'order_user', 'order_title_en', 'order_created',
            'order_price', 'order_processor', 'order_environment', 'order_status')]

    def gdo_table_query(self):
        return self.gdo_table().select()
