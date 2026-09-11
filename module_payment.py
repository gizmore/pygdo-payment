from gdo.base.GDO_Module import GDO_Module


class module_payment(GDO_Module):

    def gdo_dependencies(self):
        return ['form']

    def gdo_classes(self):
        from gdo.payment.GDO_Order import GDO_Order
        return [GDO_Order]
