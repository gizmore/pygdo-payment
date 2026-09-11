from gdo.core.GDT_Decimal import GDT_Decimal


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
        value = self.get_value()
        if value is None:
            return ''
        return f'{self.SYMBOL}{self.display_float(value, self.FRACTION_DIGITS, fill_zeroes=True)}'

    def render_html(self) -> str:
        return self.render_txt()
