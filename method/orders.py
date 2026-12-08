from gdo.payment.GDO_Order import GDO_Order
from gdo.table.MethodQueryTable import MethodQueryTable


class orders(MethodQueryTable):
    """List only orders owned by the current user, including counts and searches."""

    def gdo_needs_authentication(self) -> bool:
        return True

    def gdo_table(self):
        return GDO_Order.table()

    def gdo_table_headers(self):
        return [self.gdo_table().column(name) for name in (
            'order_id', 'order_title', 'order_created', 'order_price', 'order_processor', 'order_environment', 'order_status')]

    def gdo_table_query(self):
        return self.gdo_table().select().where(
            f'order_user={GDO_Order.quote(self._env_user.get_id())}')

    def gdo_order_default(self):
        return 'order_created DESC, order_id DESC'
