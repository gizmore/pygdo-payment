from gdo.payment.GDO_PaymentJournal import GDO_PaymentJournal
from gdo.table.MethodQueryTable import MethodQueryTable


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
            'journal_occurred', 'journal_recorded')]

    def gdo_order_default(self):
        return 'journal_recorded DESC, journal_id DESC'
