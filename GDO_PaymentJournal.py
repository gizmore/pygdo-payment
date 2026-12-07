from gdo.base.GDO import GDO
from gdo.core.GDT_AutoInc import GDT_AutoInc
from gdo.core.GDT_Object import GDT_Object
from gdo.core.GDT_String import GDT_String
from gdo.date.GDT_Created import GDT_Created
from gdo.date.GDT_Timestamp import GDT_Timestamp
from gdo.payment.GDO_Order import GDO_Order
from gdo.payment.GDT_Money import GDT_Money


class GDO_PaymentJournal(GDO):
    def gdo_cached(self):
        return False

    def gdo_columns(self):
        return [
            GDT_AutoInc('journal_id'),
            GDT_String('journal_key').ascii().maxlen(64).not_null().unique(),
            GDT_String('journal_provider').ascii().maxlen(32).not_null(),
            GDT_String('journal_environment').ascii().maxlen(8).not_null(),
            GDT_String('journal_account').ascii().maxlen(128).not_null(),
            GDT_String('journal_kind').ascii().maxlen(16).not_null(),
            GDT_String('journal_reference').ascii().maxlen(160).not_null(),
            GDT_String('journal_evidence').ascii().maxlen(160).not_null(),
            GDT_Money('journal_amount').not_null(),
            GDT_Object('journal_order').table(GDO_Order.table()),
            GDT_Timestamp('journal_occurred'),
            GDT_Created('journal_recorded'),
        ]
