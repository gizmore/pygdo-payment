from gdo.base.util.href import href
from gdo.payment.GDO_PaymentJournal import GDO_PaymentJournal
from gdo.table.MethodQueryTable import MethodQueryTable
from gdo.ui.GDT_Link import GDT_Link


class admin_journal(MethodQueryTable):
    def gdo_needs_authentication(self) -> bool:
        return True

    def gdo_user_permission(self) -> str:
        return 'admin'

    def gdo_table(self):
        return GDO_PaymentJournal.table()

    def gdo_table_headers(self):
        return [self.gdo_table().column(name) for name in (
            'journal_environment', 'journal_provider', 'journal_account', 'journal_kind',
            'journal_amount', 'journal_reference', 'journal_evidence',
            'journal_occurred', 'journal_recorded', 'journal_order')]

    def render_journal_order(self, _field, row):
        order = row.gdo_val('journal_order')
        if order and row.gdo_val('journal_environment') == 'live':
            return (GDT_Link().href(href('payment', 'journal_pdf', positional=(int(order),)))
                    .text_raw(f'#{int(order)} · PDF').render_html())
        return ''

    def gdo_order_default(self):
        return 'journal_recorded DESC, journal_id DESC'
