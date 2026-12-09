from html import escape

from gdo.base.Method import Method
from gdo.base.Trans import t
from gdo.core.GDT_UInt import GDT_UInt
from gdo.payment.GDO_PaymentJournal import GDO_PaymentJournal
from gdo.pdf.GDT_PDF import GDT_PDF


class journal_pdf(Method):
    MAX_MOVEMENTS = 200

    def gdo_connectors(self):
        return 'web'

    def gdo_needs_authentication(self):
        return True

    def gdo_user_permission(self):
        return 'admin'

    def gdo_transactional(self):
        return False

    def gdo_parameters(self):
        return [GDT_UInt('order').min(1).not_null().positional()]

    async def gdo_execute(self):
        order_id = self.param_value('order')
        result = (GDO_PaymentJournal.table().select()
                  .where(f"journal_order={int(order_id)} AND journal_environment='live'")
                  .order('journal_id ASC').limit(self.MAX_MOVEMENTS + 1).exec())
        try:
            rows = list(result)
        finally:
            result.close()
        if not rows or len(rows) > self.MAX_MOVEMENTS:
            return self.err('err_payment_journal_pdf')
        document = self.document(order_id, rows)
        return await GDT_PDF.from_html(document, filename=f'payment-journal-{int(order_id)}.pdf')

    @staticmethod
    def document(order_id, rows):
        def label(key):
            return escape(t(key))

        def cell(value):
            return f'<td>{escape(str(value if value is not None else "—"))}</td>'

        fields = ('journal_kind', 'journal_amount', 'journal_provider', 'journal_account',
                  'journal_reference', 'journal_evidence', 'journal_occurred', 'journal_recorded')
        titles = ('kind', 'amount', 'provider', 'account', 'reference', 'evidence', 'occurred', 'recorded')
        headings = ''.join(f'<th>{label("payment_journal_pdf_" + key)}</th>' for key in titles)
        movements = ''.join('<tr>' + ''.join(cell(row.gdo_val(key)) for key in fields) + '</tr>' for row in rows)
        return (f'<!doctype html><meta charset="utf-8"><style>'
                '@page { size: A4 landscape; margin: 14mm } body { font: 10pt sans-serif }'
                'table { width: 100%; table-layout: fixed; border-collapse: collapse }'
                'th,td { border: 1px solid #bbb; padding: 4px; text-align: left; overflow-wrap: anywhere }'
                '</style>'
                f'<h1>{label("mt_payment_journal_pdf")} · #{int(order_id)}</h1>'
                f'<p>{label("payment_journal_pdf_note")}</p>'
                f'<table><thead><tr>{headings}</tr></thead><tbody>{movements}</tbody></table>')
