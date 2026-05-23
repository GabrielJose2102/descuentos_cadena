from odoo import models, fields, api

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    #campo sumatorio de lineas x_total
    x_total_pedido = fields.Float(string="Total base pedido", compute='_compute_x_total_pedido', store=True)
    descuentos_validados = fields.Boolean(string="Descuentos validados", default=False)

    @api.onchange('order_line', 'amount_untaxed', 'order_line.x_dcto_vencido', 'order_line.lot_id')
    def _onchange_order_lines(self):
        self._apply_chain_discounts_fields()
        self._apply_chain_discounts()


    @api.depends('order_line.x_total')
    def _compute_x_total_pedido(self):
        for order in self:
            total = sum(line.x_total for line in order.order_line)
            order.x_total_pedido = total

    def action_confirm(self):
        res = super().action_confirm()
        self._apply_chain_discounts_fields()
        self._apply_chain_discounts()
        self.descuentos_validados = False
        return res
    
    def action_apply_chain_discounts(self):
        self._apply_chain_discounts_fields()
        self._apply_chain_discounts()
        # marcar descuentos como validados
        self.descuentos_validados = True


    def _apply_chain_discounts(self):
        for order in self:
            marca_totales = {}
            precios_iniciales = {}
            cantidades_por_producto = {}

            # Acumular cantidades por producto
            for line in order.order_line:
                pid = line.product_id.id
                cantidades_por_producto[pid] = cantidades_por_producto.get(pid, 0) + line.product_uom_qty

            # Asignar precios iniciales y calcular totales por marca
            for line in order.order_line:
                product = line.product_id
                pid = product.id
                cantidad = line.product_uom_qty or 1.0

                if not line.x_precio:
                    precio_final = product.lst_price  # Precio base de ficha

                    if order.pricelist_id:
                        dominio = [
                            ('pricelist_id', '=', order.pricelist_id.id),
                            '|',
                            ('product_tmpl_id', '=', product.product_tmpl_id.id),
                            ('product_id', '=', product.id)
                        ]
                        reglas = order.env['product.pricelist.item'].search(dominio)

                        if not reglas:
                            dominio_global = [
                                ('pricelist_id', '=', order.pricelist_id.id),
                                ('applied_on', '=', '3_global')
                            ]
                            reglas = order.env['product.pricelist.item'].search(dominio_global)

                        for regla in reglas:
                            if regla.compute_price == 'percentage' and regla.percent_price != 0:
                                monto_porcentaje = product.lst_price * (abs(regla.percent_price) / 100)
                                if regla.percent_price < 0:
                                    precio_final = product.lst_price + monto_porcentaje
                                else:
                                    precio_final = product.lst_price - monto_porcentaje
                                break
                            elif regla.compute_price == 'fixed' and regla.fixed_price > 0:
                                precio_final = regla.fixed_price
                                break

                    precios_iniciales[pid] = precio_final
                    line.x_precio = precio_final

                price_final = precios_iniciales.get(pid, line.price_unit)

                if product.product_tmpl_id.x_marca and not product.product_tmpl_id.x_fuera:
                    marca = product.product_tmpl_id.x_marca.id
                    marca_totales[marca] = marca_totales.get(marca, 0) + line.importe_sin_monto

            # Aplicar descuentos por volumen
            for line in order.order_line:
                product = line.product_id
                pid = product.id
                total_qty = cantidades_por_producto.get(pid, 0)

                cortes = [
                    (product.x_cant_corte_04, product.x_porcentaje_desc_04),
                    (product.x_cant_corte_03, product.x_porcentaje_desc_03),
                    (product.x_cant_corte_02, product.x_porcentaje_desc_02),
                    (product.x_cant_corte_01, product.x_porcentaje_desc_01),
                ]

                descuento_volumen = 0.0
                if not line.x_dcto_vencido:
                    for corte, desc in cortes:
                        if corte > 0 and total_qty >= corte:
                            descuento_volumen = desc
                            break

                line.x_dcto_volumen = descuento_volumen

            # Aplicar descuentos en cascada
            for line in order.order_line:
                product = line.product_id
                tmpl = product.product_tmpl_id
                marca = tmpl.x_marca
                price_final = line.x_precio
                descuento_monto = 0

                if not tmpl.x_fuera and marca and marca.id in marca_totales:
                    total_marca = marca_totales[marca.id]
                    d1 = marca.x_dcto_corte if total_marca >= marca.x_corte else 0
                    d2 = marca.x_dcto_corte_02 if total_marca >= marca.x_corte_02 else 0
                    descuento_monto = max(d1, d2)

                    line.x_dcto_monto = 0 if line.x_dcto_volumen else descuento_monto

                # Aplicar descuentos según prioridad
                if line.x_dcto_vencido > 0:
                    price_final *= (1 - line.x_dcto_vencido / 100)
                    line.update({
                        'price_unit': price_final,
                        'x_dcto_marca': 0,
                        'x_dcto_cliente': 0,
                        'x_dcto_monto': 0,
                        'x_dcto_volumen': 0
                    })
                else:
                    price_final *= (1 - line.x_dcto_marca / 100)
                    price_final *= (1 - line.x_dcto_cliente / 100)
                    if line.x_dcto_volumen == 0:
                        price_final *= (1 - line.x_dcto_monto / 100)
                    price_final *= (1 - line.x_dcto_volumen / 100)

                    line.price_unit = price_final





    #@api.depends('amount_untaxed', 'order_line.x_dcto_vencido', 'order_line.lot_id')
    def _apply_chain_discounts_fields(self):
        for order in self:
            marca_totales = {}
            precios_iniciales = {}
            cantidades_por_producto = {}

            # Acumular cantidades por producto
            for line in order.order_line:
                pid = line.product_id.id
                cantidades_por_producto[pid] = cantidades_por_producto.get(pid, 0) + line.product_uom_qty

            # Asignar precios iniciales y calcular totales por marca
            for line in order.order_line:
                product = line.product_id
                pid = product.id
                cantidad = line.product_uom_qty or 1.0

                if not line.x_precio:
                    precio_final = product.lst_price  # Precio base de ficha

                    if order.pricelist_id:
                        dominio = [
                            ('pricelist_id', '=', order.pricelist_id.id),
                            '|',
                            ('product_tmpl_id', '=', product.product_tmpl_id.id),
                            ('product_id', '=', product.id)
                        ]
                        reglas = order.env['product.pricelist.item'].search(dominio)

                        if not reglas:
                            dominio_global = [
                                ('pricelist_id', '=', order.pricelist_id.id),
                                ('applied_on', '=', '3_global')
                            ]
                            reglas = order.env['product.pricelist.item'].search(dominio_global)

                        for regla in reglas:
                            if regla.compute_price == 'percentage' and regla.percent_price != 0:
                                monto_porcentaje = product.lst_price * (abs(regla.percent_price) / 100)
                                if regla.percent_price < 0:
                                    precio_final = product.lst_price + monto_porcentaje
                                else:
                                    precio_final = product.lst_price - monto_porcentaje
                                break
                            elif regla.compute_price == 'fixed' and regla.fixed_price > 0:
                                precio_final = regla.fixed_price
                                break

                    precios_iniciales[pid] = precio_final
                    line.x_precio = precio_final

                price_final = precios_iniciales.get(pid, line.price_unit)

                if product.product_tmpl_id.x_marca and not product.product_tmpl_id.x_fuera:
                    marca = product.product_tmpl_id.x_marca.id
                    marca_totales[marca] = marca_totales.get(marca, 0) + line.importe_sin_monto

            # Aplicar descuentos por volumen
            for line in order.order_line:
                product = line.product_id
                pid = product.id
                total_qty = cantidades_por_producto.get(pid, 0)

                cortes = [
                    (product.x_cant_corte_04, product.x_porcentaje_desc_04),
                    (product.x_cant_corte_03, product.x_porcentaje_desc_03),
                    (product.x_cant_corte_02, product.x_porcentaje_desc_02),
                    (product.x_cant_corte_01, product.x_porcentaje_desc_01),
                ]

                descuento_volumen = 0.0
                if not line.x_dcto_vencido:
                    for corte, desc in cortes:
                        if corte > 0 and total_qty >= corte:
                            descuento_volumen = desc
                            break

                line.x_dcto_volumen = descuento_volumen

            # Aplicar descuentos en cascada (sin usar x_dcto_monto)
            for line in order.order_line:
                product = line.product_id
                tmpl = product.product_tmpl_id
                price_final = line.x_precio

                # Aplicar descuentos según prioridad
                if line.x_dcto_vencido > 0:
                    price_final *= (1 - line.x_dcto_vencido / 100)
                    line.update({
                        'x_dcto_marca': 0,
                        'x_dcto_cliente': 0,
                        'x_dcto_volumen': 0,
                        'precios_descuento': price_final,
                    })
                else:
                    price_final *= (1 - line.x_dcto_marca / 100)
                    price_final *= (1 - line.x_dcto_cliente / 100)
                    price_final *= (1 - line.x_dcto_volumen / 100)

                    line.precios_descuento = price_final





class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    x_precio = fields.Float(string="Precio base", readonly=True)

    #descuento sin monto
    precios_descuento = fields.Float(string="Precio con descuentos", store=True)

    #campo que guarda la multiplicacion de x_precio * cantidad
    x_total = fields.Float(string="Total base", compute='_compute_x_total', store=True)
    importe_sin_monto = fields.Monetary(string="Importe sin descuento monto", compute='_compute_x_total', store=True)
    
    #funcion que calcula x_total
    @api.depends('x_precio', 'product_uom_qty', 'precios_descuento')
    def _compute_x_total(self):
        for line in self:
            line.x_total = line.x_precio * line.product_uom_qty
            line.importe_sin_monto = line.precios_descuento * line.product_uom_qty