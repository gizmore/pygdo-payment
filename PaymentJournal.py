import hashlib
import json
import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from gdo.base.Application import Application
from gdo.payment.GDO_Order import GDO_Order
from gdo.payment.GDO_PaymentJournal import GDO_PaymentJournal


class PaymentJournal:
    """Record verified EUR movements independently of order fulfillment."""

    KINDS = frozenset({'capture', 'fee', 'payout', 'refund', 'chargeback', 'reversal'})

    @staticmethod
    def _identifier(value, length):
        if not isinstance(value, str) or len(value) > length or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:/-]*', value):
            raise ValueError('Invalid payment journal identifier')
        return value

    @classmethod
    def fields(cls, *, provider, environment, account, kind, reference, evidence, amount,
               currency='EUR', order_id=None, occurred_at=None):
        provider = cls._identifier(provider, 32)
        account = cls._identifier(account, 128)
        reference = cls._identifier(reference, 160)
        evidence = cls._identifier(evidence, 160)
        if environment not in ('live', 'sandbox') or kind not in cls.KINDS or currency != 'EUR':
            raise ValueError('Unsupported payment journal movement')
        try:
            amount = Decimal(str(amount))
            cents = Decimal('0.01')
            if not (amount.is_finite() and 0 < amount <= Decimal('999999999.99') and amount == amount.quantize(cents)):
                raise ValueError('Invalid payment journal amount')
        except InvalidOperation:
            raise ValueError('Invalid payment journal amount') from None
        if order_id is not None:
            order_id = str(order_id)
            if not re.fullmatch(r'[1-9][0-9]{0,19}', order_id):
                raise ValueError('Invalid payment journal order')
        if occurred_at is not None:
            if not isinstance(occurred_at, datetime) or occurred_at.utcoffset() is None:
                raise ValueError('Payment journal time requires a timezone')
            occurred_at = occurred_at.astimezone(timezone.utc).isoformat(sep=' ', timespec='milliseconds')[:-6]
        key = hashlib.sha256(json.dumps([provider, environment, account, kind, reference],
                                        separators=(',', ':')).encode()).hexdigest()
        return {'journal_key': key, 'journal_provider': provider, 'journal_environment': environment,
                'journal_account': account, 'journal_kind': kind, 'journal_reference': reference,
                'journal_evidence': evidence, 'journal_amount': format(amount, '.2f'),
                'journal_order': order_id, 'journal_occurred': occurred_at}

    @staticmethod
    def _matches(row, fields):
        for key, expected in fields.items():
            actual = row[key]
            if key == 'journal_amount':
                if Decimal(actual) != Decimal(expected):
                    return False
            elif key == 'journal_occurred' and actual is not None:
                # DB results can contain a datetime or a timestamp string.
                actual = datetime.fromisoformat(str(actual)).isoformat(sep=' ', timespec='milliseconds')
                if actual != expected:
                    return False
            elif (str(actual) if actual is not None else None) != expected:
                return False
        return True

    @classmethod
    def record(cls, **movement):
        """Append one movement; identical retries are no-ops, conflicts fail closed."""
        fields = cls.fields(**movement)
        db = Application.db()
        if db.is_in_transaction():
            raise RuntimeError('Payment journal needs its own transaction')
        db.begin()
        try:
            if order_id := fields['journal_order']:
                order = (GDO_Order.table().select().where(f'order_id={order_id}')
                         .for_update().exec().fetch_assoc())
                if not order:
                    raise ValueError('Unknown payment journal order')
                if order['order_environment'] != fields['journal_environment']:
                    raise ValueError('Payment journal environment does not match the order')
            table = GDO_PaymentJournal.table()
            key = table.quote(fields['journal_key'])
            existing = (table.select().where(f'journal_key={key}')
                        .for_update().exec().fetch_assoc())
            if existing and not cls._matches(existing, fields):
                raise ValueError('Conflicting payment journal movement')
            if not existing:
                GDO_PaymentJournal.blank(fields).insert()
            db.commit()
            return not existing
        except BaseException:
            db.rollback()
            raise
