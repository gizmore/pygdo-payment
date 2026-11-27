from unittest.mock import MagicMock, patch

from gdo.base.Application import Application
from gdo.base.Cache import Cache
from gdo.base.Render import Mode
from gdo.message.GDT_HTML import GDT_HTML
from gdo.payment.method.choose import choose
from gdo.payment_paypal.method.cancel import cancel
from gdo.shop.GDO_ShopPurchase import GDO_ShopPurchase
from datetime import datetime, timedelta, timezone
import asyncio
from gdotest.TestUtil import GDOTestCase


class PaymentCardTest(GDOTestCase):
    def setUp(self):
        Cache.init()
        Application.mode(Mode.render_cli)

    def test_order_details_are_html_escaped(self):
        method = choose()
        method._env_user = MagicMock()
        method.param_val = MagicMock(return_value='token')
        method.msg = MagicMock()
        order = MagicMock()
        order.gdo_val.return_value = 'pending'
        order.get_item.return_value.gdo_payment_description.return_value = '<script>bad</script>'
        with patch('gdo.payment.method.choose.GDO_Order.for_user', return_value=order), \
                patch('gdo.payment.method.choose.PaymentModule.available', return_value=[object()]), \
                patch('gdo.form.MethodForm.MethodForm.render_page', return_value=GDT_HTML()):
            result = method.render_page()
        rendered = result.get_fields()[0].render_html()
        self.assertNotIn('<script>', rendered)
        self.assertIn('&lt;script&gt;', rendered)

    def test_shop_reservation_expiry_disables_new_payment(self):
        user = MagicMock()
        user.get_id.return_value = '42'
        purchase = GDO_ShopPurchase.blank({'purchase_owner': '42'})
        for delta, expected in ((-60, False), (60, True)):
            deadline = (datetime.now(timezone.utc) + timedelta(seconds=delta)).strftime('%Y-%m-%d %H:%M:%S UTC')
            with patch.object(purchase, 'gdo_value', return_value={'reservation_expires': deadline}):
                self.assertEqual(expected, purchase.gdo_payment_available(user, None))
        user.get_id.return_value = '43'
        self.assertFalse(purchase.gdo_payment_available(user, None))

    def test_provider_is_not_called_when_payment_unavailable(self):
        method = choose()
        method._env_user = MagicMock()
        method.param_val = MagicMock(return_value='token')
        method.err = MagicMock()
        order = MagicMock()
        order.gdo_val.return_value = 'pending'
        order.get_item.return_value.gdo_payment_available.return_value = False
        with patch('gdo.payment.method.choose.GDO_Order.for_user', return_value=order), \
                patch('gdo.payment.method.choose.PaymentModule.available') as providers:
            asyncio.run(method.form_submitted('provider'))
        providers.assert_not_called()
        method.err.assert_called_once_with('err_payment_unavailable')

    def test_provider_cancel_return_does_not_modify_order(self):
        method = cancel()
        method._env_user = MagicMock()
        method.param_val = MagicMock(return_value='token')
        method.msg = MagicMock()
        order = MagicMock()
        with patch('gdo.payment_paypal.method.cancel.GDO_Order.for_user', return_value=order):
            method.gdo_execute()
        method.msg.assert_called_once_with('msg_payment_cancelled')
        order.save_vals.assert_not_called()
        order.save_val.assert_not_called()
