import unittest
from unittest.mock import MagicMock, Mock, patch

from gdo.base.Application import Application
from gdo.base.Render import Mode
from gdo.payment.GDO_PaymentJournal import GDO_PaymentJournal
from gdo.payment.method.admin_journal import admin_journal
from gdo.payment.method.journal_pdf import journal_pdf


class JournalPDFTest(unittest.IsolatedAsyncioTestCase):
    async def test_admin_gets_a_private_pdf_of_live_order_movements(self):
        method = journal_pdf.__new__(journal_pdf)
        self.assertTrue(method.gdo_needs_authentication())
        self.assertEqual('admin', method.gdo_user_permission())
        self.assertEqual('web', method.gdo_connectors())
        capture = Mock()
        capture.gdo_val.side_effect = {'journal_kind': 'capture', 'journal_amount': '12.30',
                                       'journal_reference': 'capture-123'}.get
        result = MagicMock()
        result.__iter__.return_value = [capture]
        with (patch.object(GDO_PaymentJournal, 'table') as table,
              patch.object(journal_pdf, 'param_value', return_value=19),
              patch.object(Application, 'IS_HTTP', True),
              patch('gdo.payment.method.journal_pdf.t', side_effect=lambda key: key)):
            query = table.return_value.select.return_value
            query.where.return_value.order.return_value.limit.return_value.exec.return_value = result
            pdf = await method.gdo_execute()
        self.assertTrue(pdf.body.startswith(b'%PDF-'))
        self.assertEqual('payment-journal-19.pdf', pdf.filename)
        query.where.assert_called_once_with("journal_order=19 AND journal_environment='live'")
        result.close.assert_called_once()
        with patch.object(Application, 'header') as header, patch.object(Application, 'status'):
            pdf.prepare()
        header.assert_any_call('Cache-Control', 'private, no-store')

    def test_document_escapes_values_and_lists_fees_separately(self):
        payment, fee = Mock(), Mock()
        payment.gdo_val.side_effect = {'journal_kind': 'capture', 'journal_amount': '12.30',
                                       'journal_reference': '<capture>'}.get
        fee.gdo_val.side_effect = {'journal_kind': 'fee', 'journal_amount': '0.60'}.get
        with patch('gdo.payment.method.journal_pdf.t', side_effect=lambda key: key):
            html = journal_pdf.document(19, [payment, fee])
        self.assertIn('<td>capture</td><td>12.30</td>', html)
        self.assertIn('<td>fee</td><td>0.60</td>', html)
        self.assertIn('&lt;capture&gt;', html)
        self.assertNotIn('<capture>', html)

    def test_journal_links_only_orders_with_live_movements(self):
        method = admin_journal.__new__(admin_journal)
        row = Mock()
        with (patch('gdo.payment.method.admin_journal.href', return_value='/journal-pdf') as href,
              patch.object(Application, 'get_mode', return_value=Mode.render_html)):
            row.gdo_val.side_effect = {'journal_order': '19', 'journal_environment': 'sandbox'}.get
            self.assertEqual('', method.render_journal_order(None, row))
            href.assert_not_called()
            row.gdo_val.side_effect = {'journal_order': '19', 'journal_environment': 'live'}.get
            self.assertIn('#19 · PDF', method.render_journal_order(None, row))
            href.assert_called_once_with('payment', 'journal_pdf', positional=(19,))
