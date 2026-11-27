import json
import secrets
from decimal import Decimal, ROUND_HALF_UP

from gdo.base.Application import Application
from gdo.base.GDO import GDO
from gdo.base.ModuleLoader import ModuleLoader
from gdo.base.Trans import Trans
from gdo.core.GDT_AutoInc import GDT_AutoInc
from gdo.core.GDT_String import GDT_String
from gdo.core.GDT_Serialize import GDT_Serialize
from gdo.core.GDT_User import GDT_User
from gdo.date.GDT_Created import GDT_Created
from gdo.payment.GDT_Money import GDT_Money
from gdo.payment.WithPayment import WithPayment


class GDO_Order(GDO):
    """Immutable checkout snapshot; fulfilment and paid marker commit together."""

    def gdo_cached(self):
        return False

    def gdo_columns(self):
        return [
            GDT_AutoInc('order_id'),
            GDT_String('order_token').maxlen(64).not_null().unique(),
            GDT_User('order_user').not_null(),
            GDT_String('order_title_en').maxlen(512),
            GDT_String('order_title').maxlen(512),
            GDT_String('order_language').maxlen(16),
            GDT_Money('order_price').not_null(),
            GDT_Serialize('order_item').not_null(),
            GDT_String('order_processor').maxlen(64),
            GDT_String('order_remote_id').maxlen(64).unique(),
            GDT_String('order_capture_id').maxlen(64).unique(),
            GDT_String('order_status').maxlen(16).not_null().initial('pending'),
            GDT_Created('order_created'),
        ]

    @classmethod
    def create_for(cls, item, user):
        if not isinstance(item, GDO) or not isinstance(item, WithPayment) or not item.gdo_can_purchase(user):
            raise ValueError('Item cannot be purchased')
        price = Decimal(str(item.gdo_price(user))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        if not price.is_finite() or price <= 0:
            raise ValueError('Invalid order price')
        language = user.get_lang_iso()
        with Trans('en'):
            title_en = item.gdo_payment_title()
        with Trans(language):
            title = item.gdo_payment_title()
        return cls.blank({
            'order_token': secrets.token_hex(24),
            'order_user': user.get_id(),
            'order_price': str(price),
            'order_title_en': title_en,
            'order_title': title,
            'order_language': language,
            'order_item': json.dumps({'class': type(item).__name__, 'vals': item._vals}),
        }).save()

    def get_title(self):
        return self.gdo_val('order_title') or self.gdo_val('order_title_en') or self.get_item().gdo_payment_title()

    def get_item(self):
        snapshot = self.gdo_value('order_item')
        # Only classes provided by enabled modules may be restored. No pickle
        # or arbitrary import supplied by a checkout request.
        for module in ModuleLoader.instance().enabled():
            for cls in module.gdo_classes():
                if cls.__name__ == snapshot['class'] and issubclass(cls, WithPayment):
                    return cls.blank(snapshot['vals'])
        raise ValueError('Order item module unavailable')

    @classmethod
    def for_user(cls, token, user):
        order = cls.table().get_by_vals({'order_token': token, 'order_user': user.get_id()})
        if order is None:
            raise ValueError('Unknown order')
        return order

    async def complete(self, capture_id, processor=None):
        db = Application.db()
        if db.is_in_transaction():
            raise RuntimeError('Payment needs its own transaction')
        db.begin()
        try:
            row = self.select().where(self.pk_where()).for_update().exec().fetch_assoc()
            if row['order_status'] in ('paid', 'needs_review'):
                self.set_vals(row, dirty=False)
                db.commit()
                return False
            self.set_vals(row, dirty=False)
            user = self.gdo_value('order_user')
            outcome = await self.get_item().gdo_capture(user, self, capture_id,
                                                        processor or self.gdo_val('order_processor'))
            if outcome == 'needs_review':
                # The orderable must have recorded the verified capture in this
                # transaction; never expose it as an ordinary paid order.
                recorded = self.select().where(self.pk_where()).for_update().exec().fetch_assoc()
                if not recorded or recorded['order_status'] != 'needs_review':
                    raise ValueError('Capture review was not recorded')
                self.set_val('order_status', 'needs_review', False)
                db.commit()
                return False
            if not outcome:
                raise ValueError('Order fulfilment failed')
            values = {'order_status': 'paid', 'order_capture_id': capture_id}
            if processor is not None:
                values['order_processor'] = processor
            self.save_vals(values)
            db.commit()
            return True
        except BaseException:
            db.rollback()
            raise
