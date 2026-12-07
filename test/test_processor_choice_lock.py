import unittest
from unittest.mock import MagicMock, patch

from gdo.payment.method.choose import choose


class ProcessorChoiceLockTest(unittest.IsolatedAsyncioTestCase):
    async def test_order_is_reread_and_cannot_switch_after_another_processor_binds(self):
        method = object.__new__(choose)
        method._env_user = MagicMock()
        method.param_val = MagicMock(return_value='token')
        method.err = MagicMock()
        initial, locked = MagicMock(), MagicMock()
        initial.get_id.return_value = '7'
        locked.gdo_val.side_effect = {
            'order_status': 'pending', 'order_processor': 'payment_paypal',
        }.get
        prefix = 'gdo.payment.method.choose'
        with (patch(f'{prefix}.DBLock') as lock,
              patch(f'{prefix}.GDO_Order.for_user', side_effect=[initial, locked]) as lookup,
              patch(f'{prefix}.PaymentModule.available') as processors):
            await method.form_submitted('payment_stripe')
        self.assertEqual(2, lookup.call_count)
        lock.assert_called_once_with('payment-choice:7', 2)
        processors.assert_not_called()
        method.err.assert_called_once_with('err_payment_unavailable')
