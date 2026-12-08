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

    def test_sandbox_checkout_only_for_authenticated_staff(self):
        from gdo.payment.module_payment import module_payment

        config = {'payment_mode': 'sandbox'}
        module = module_payment()
        user = MagicMock()
        user.is_system.return_value = False
        user.is_authenticated.return_value = True
        with patch.object(module, 'get_config_val', side_effect=config.get):
            user.is_staff.return_value = False
            self.assertEqual('live', module.checkout_environment(user))
            user.is_staff.return_value = True
            self.assertEqual('sandbox', module.checkout_environment(user))
            user.is_authenticated.return_value = False
            self.assertEqual('live', module.checkout_environment(user))
            user.is_authenticated.return_value = True
            config['payment_mode'] = 'live'
            self.assertEqual('live', module.checkout_environment(user))

    def test_order_details_are_html_escaped(self):
        method = choose()
        method._env_user = MagicMock()
        method.param_val = MagicMock(return_value='token')
        method.msg = MagicMock()
        order = MagicMock()
        order.gdo_val.return_value = 'pending'
        order.get_item.return_value.gdo_payment_is_paused.return_value = False
        order.get_item.return_value.gdo_payment_description.return_value = '<script>bad</script>'
        with patch('gdo.payment.method.choose.GDO_Order.for_user', return_value=order), \
                patch('gdo.payment.method.choose.PaymentModule.available', return_value=[MagicMock()]), \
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
        order.get_item.return_value.gdo_payment_is_paused.return_value = False
        order.get_item.return_value.gdo_payment_available.return_value = False
        with patch('gdo.payment.method.choose.GDO_Order.for_user', return_value=order), \
                patch('gdo.payment.method.choose.DBLock'), \
                patch('gdo.payment.method.choose.PaymentModule.available') as providers:
            asyncio.run(method.form_submitted('provider'))
        providers.assert_not_called()
        method.err.assert_called_once_with('err_payment_unavailable')

    def test_paused_checkout_rejects_payment_before_any_provider(self):
        order = MagicMock()
        order.gdo_val.side_effect = {'order_status': 'pending', 'order_processor': None}.get
        order.get_item.return_value.gdo_payment_is_paused.return_value = True
        method = choose()
        method._env_user = MagicMock()
        method.param_val = MagicMock(return_value='token')
        method.err = MagicMock()
        with patch('gdo.payment.method.choose.GDO_Order.for_user', return_value=order), \
                patch('gdo.payment.method.choose.DBLock'), \
                patch('gdo.payment.method.choose.PaymentModule.available') as providers:
            asyncio.run(method.form_submitted('payment_stripe'))
        providers.assert_not_called()
        method.err.assert_called_once_with('err_payment_checkout_paused')

    def test_release_skips_paid_cancelled_and_already_journaled_orders(self):
        from gdo.payment.GDO_Order import GDO_Order
        from gdo.payment.GDO_PaymentJournal import GDO_PaymentJournal

        order = MagicMock()
        db = MagicMock()
        db.is_in_transaction.return_value = False
        row = order.select.return_value.where.return_value.for_update.return_value.nocache.return_value.exec.return_value
        journal = MagicMock()
        captured = (journal.select.return_value.where.return_value.first.return_value.for_update.return_value
                    .nocache.return_value.exec.return_value.fetch_assoc)
        with patch.object(Application, 'db', return_value=db), \
                patch.object(GDO_PaymentJournal, 'table', return_value=journal):
            for status, processor, has_capture, expected in (
                    ('paid', 'payment_stripe', False, False),
                    ('cancelled', 'payment_stripe', False, False),
                    ('pending', 'payment_bank', False, False),
                    ('pending', 'payment_stripe', True, False),
                    ('pending', 'payment_stripe', False, True)):
                with self.subTest(status=status, processor=processor, has_capture=has_capture):
                    order.save_val.reset_mock()
                    order.get_item.reset_mock()
                    row.fetch_assoc.return_value = {'order_status': status, 'order_processor': processor,
                                                    'order_capture_id': None}
                    captured.return_value = {'journal_id': 1} if has_capture else None
                    self.assertIs(expected, GDO_Order.release_payment_hold(order, 'payment_stripe'))
                    if expected:
                        order.get_item.return_value.gdo_release_payment_hold.assert_called_with(order)
                        order.save_val.assert_called_once_with('order_status', 'cancelled')
                    else:
                        order.get_item.assert_not_called()
                        order.save_val.assert_not_called()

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
