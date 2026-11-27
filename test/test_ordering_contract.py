from gdo.payment.WithOrdering import WithOrdering
from gdo.payment.WithPayment import WithPayment
from gdo.shop.GDO_ShopPurchase import GDO_ShopPurchase
from gdotest.TestUtil import GDOTestCase
from unittest.mock import AsyncMock, patch
import asyncio


class OrderingContractTest(GDOTestCase):
    def test_ordering_is_payable_and_requires_explicit_items(self):
        item = WithOrdering()
        self.assertIsInstance(item, WithPayment)
        self.assertFalse(item.gdo_needs_shipping(None))
        with self.assertRaises(NotImplementedError):
            item.gdo_order_items(None)

    def test_existing_purchase_defaults_to_no_shipping(self):
        self.assertFalse(WithPayment().gdo_needs_shipping(None))

    def test_shop_shipping_hook_uses_product_snapshot_not_charges(self):
        purchase = GDO_ShopPurchase()
        cases = [([], False),
                 ([{'kind': 'charge', 'product_type': 'physical'}], False),
                 ([{'kind': 'product', 'product_type': 'digital'}], False),
                 ([{'kind': 'product', 'product_type': 'physical'},
                   {'kind': 'product', 'product_type': 'digital'}], True)]
        for lines, expected in cases:
            with self.subTest(lines=lines), patch.object(purchase, 'gdo_value', return_value={'lines': lines}):
                self.assertEqual(expected, purchase.gdo_needs_shipping(None))

    def test_existing_purchase_callback_is_preserved(self):
        purchase = WithPayment()
        purchase.gdo_purchased = AsyncMock(return_value=True)
        self.assertTrue(asyncio.run(purchase.gdo_capture('user', 'order', 'capture', 'provider')))
        purchase.gdo_purchased.assert_awaited_once_with('user')
