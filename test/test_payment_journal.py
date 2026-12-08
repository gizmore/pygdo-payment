import os
import unittest
from datetime import datetime
from decimal import Decimal
from unittest.mock import patch

from gdo.base.Application import Application
from gdo.payment.GDO_Order import GDO_Order
from gdo.payment.GDO_PaymentJournal import GDO_PaymentJournal
from gdo.payment.PaymentJournal import PaymentJournal


def movement(**values):
    return {'provider': 'paypal', 'environment': 'sandbox', 'account': 'primary',
            'kind': 'capture', 'reference': 'capture-1', 'evidence': 'order-1',
            'amount': '12.30', **values}


class PaymentJournalTest(unittest.TestCase):
    def test_namespace_and_amount(self):
        fields = PaymentJournal.fields(**movement())
        self.assertEqual('12.30', fields['journal_amount'])
        self.assertEqual(fields, PaymentJournal.fields(**movement(amount='12.3000')))
        for change in ({'environment': 'live'}, {'kind': 'refund'}, {'account': 'secondary'},
                       {'provider': 'bank'}, {'reference': 'other'}):
            self.assertNotEqual(fields['journal_key'], PaymentJournal.fields(**movement(**change))['journal_key'])

    def test_bad_values_are_rejected(self):
        for change in ({'amount': 'NaN'}, {'amount': '0.001'}, {'amount': '0'}, {'amount': '-1'},
                       {'currency': 'USD'}, {'kind': 'credits'}, {'reference': '=unsafe'},
                       {'order_id': '0 OR 1'}, {'occurred_at': datetime(2026, 12, 1)}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                PaymentJournal.fields(**movement(**change))

    def test_provider_time_kept_in_utc(self):
        fields = PaymentJournal.fields(**movement(occurred_at=datetime.fromisoformat('2026-12-01T10:20:30+01:00')))
        self.assertEqual('2026-12-01 09:20:30.000', fields['journal_occurred'])
        self.assertTrue(PaymentJournal._matches(dict(fields, journal_amount='12.3000',
                                                     journal_occurred='2026-12-01 09:20:30'), fields))


@unittest.skipUnless(os.environ.get('PAYMENT_MYSQL_TEMP_TEST') == '1', 'requires isolated MySQL test config')
class PaymentJournalMySQLTest(unittest.TestCase):
    def test_month_sample_with_database_deduplication(self):
        Application.init_test(os.getcwd())
        if Application.config('db.name') != 'pygdo_test' or not (db := Application.db()):
            self.skipTest('isolated pygdo_test database unavailable')
        original = db.query
        with patch.object(db, 'query', side_effect=lambda sql, *args, **kwargs:
                          original(sql.replace('CREATE TABLE IF NOT EXISTS ', 'CREATE TEMPORARY TABLE ', 1),
                                   *args, **kwargs)):
            for model in (GDO_Order, GDO_PaymentJournal):
                table = model.table()
                db.create_table(table)
                self.addCleanup(original, f'DROP TEMPORARY TABLE IF EXISTS {table.gdo_table_name()}')
        order = GDO_Order.blank({'order_token': 'journal-test-order', 'order_user': '1', 'order_price': '12.30',
                                 'order_environment': 'sandbox',
                                 'order_item': '{}'}).insert()
        cap = movement(order_id=order.get_id(), occurred_at=datetime.fromisoformat('2026-12-01T10:20:30+01:00'))
        self.assertTrue(PaymentJournal.record(**cap))
        self.assertFalse(PaymentJournal.record(**cap))
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            PaymentJournal.record(**dict(cap, amount='12.31'))
        # A synthetic statement: 12.30 gross, 0.30 fee, 2.00 refunded, 10.00 paid out.
        for kind, amount in [('fee', '0.30'), ('refund', '2.00'), ('payout', '10.00')]:
            self.assertTrue(PaymentJournal.record(**movement(kind=kind, reference=f'{kind}-1', amount=amount)))
        with self.assertRaisesRegex(ValueError, 'environment'):
            PaymentJournal.record(**dict(cap, environment='live'))
        self.assertTrue(PaymentJournal.record(**dict(cap, environment='live', order_id=None)))
        rows = table.select().where("journal_environment='sandbox'").exec()
        totals = {row.gdo_val('journal_kind'): Decimal(row.gdo_val('journal_amount')) for row in rows}
        self.assertEqual(4, int(table.select('COUNT(*)').where("journal_environment='sandbox'").exec().fetch_val()))
        self.assertEqual({'capture': Decimal('12.30'), 'fee': Decimal('0.30'),
                          'refund': Decimal('2.00'), 'payout': Decimal('10.00')}, totals)
        self.assertEqual(totals['capture'] - totals['fee'] - totals['refund'], totals['payout'])
