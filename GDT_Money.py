from gdo.core.GDT_Decimal import GDT_Decimal
from decimal import Decimal, ROUND_HALF_UP


class GDT_Money(GDT_Decimal):
    """A EUR money amount stored as an exact DECIMAL value."""

    CURRENCY = 'EUR'
    SYMBOL = '€'
    FRACTION_DIGITS = 2

    def __init__(self, name: str):
        super().__init__(name)
        self.digits(13, 4).precision(self.FRACTION_DIGITS).fill_zeroes(True)
        self.label('price').icon('money')

    def render_txt(self) -> str:
        value = self.get_val()
        if value is None:
            return ''
        value = Decimal(value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        return f'{self.display_float(value, self.FRACTION_DIGITS, fill_zeroes=True)} {self.SYMBOL}'

    def render_html(self) -> str:
        return self.render_txt()
