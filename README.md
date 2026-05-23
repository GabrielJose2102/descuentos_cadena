# 🚀 Descuentos de Cadena en Ventas Casagri

## 📋 1. Cabecera de Presentación

*   **Nombre Técnico:** `descuentos_cadena`
*   **Nombre Comercial:** Sistema de Descuentos en Cascada Casagri
*   **Autor:** **Ing. Gabriel Torrealba (Software Engineer)**
*   **Sistema:** Odoo 18 (Enterprise/Community)
*   **Lenguajes:** Python, XML
*   **Orientación:** Optimización de la gestión de precios y fidelización de clientes.
*   **Problema que resuelve:** Automatiza la aplicación de múltiples capas de descuentos que el estándar de Odoo no maneja de forma nativa en un solo flujo, tales como descuentos por volumen acumulado, descuentos por marca (basados en montos mínimos) y prioridades de descuentos excluyentes.

---

## 💡 2. Explicación de Lógica de Negocio

Este módulo está diseñado para empresas con estructuras comerciales complejas que requieren incentivar la compra por volumen y por fidelidad a marcas específicas.

**Puntos Clave:**
*   **Descuentos por Marca:** Si la compra total de productos de una marca específica supera ciertos umbrales de monto (cortes), se aplica un descuento automático a todas las líneas de esa marca.
*   **Descuentos por Volumen de Producto:** Premia la cantidad de unidades de un mismo producto en el pedido, aplicando porcentajes de descuento según escalas preconfiguradas.
*   **Cascada de Descuentos:** Los descuentos se aplican de forma sucesiva (uno tras otro sobre el precio resultante), asegurando una transparencia total en el precio final para el cliente.
*   **Protección de Margen (Descuento Vencido):** Permite definir un "descuento vencido" que, de existir, actúa como precio especial único, desactivando el resto de los descuentos promocionales para proteger la rentabilidad de la operación.

---

## 🛠️ 3. Explicación Técnica

El módulo extiende los modelos `sale.order` y `sale.order.line` mediante herencia clásica de Odoo.

### Arquitectura de Datos
*   **Cálculo Dinámico:** Utiliza el decorador `@api.onchange` para recalcular los precios en tiempo real mientras el vendedor edita las líneas, y asegura la consistencia en la confirmación del pedido mediante el override de `action_confirm`.
*   **Integración con Tarifas (Pricelists):** El sistema extrae el precio base (`x_precio`) respetando las reglas de la tarifa seleccionada (fijo o porcentaje), sirviendo como punto de partida para la cascada.
*   **Métodos Principales:**
    *   `_apply_chain_discounts`: El núcleo del motor de cálculo. Gestiona diccionarios de acumulación para procesar totales por marca y cantidades por producto de forma eficiente en una sola pasada.
    *   `_compute_x_total`: Campos computados con `store=True` para garantizar que los totales base y montos sin descuentos adicionales sean reportables y visibles en vistas tipo lista/pivote.

### Jerarquía de Aplicación de Descuentos
1.  **Prioridad Máxima:** Si `x_dcto_vencido > 0`, se aplica solo este y se limpian los demás campos de descuento.
2.  **Flujo Secuencial:**
    *   `Precio Base` ➡️ `- % Dcto Marca` ➡️ `- % Dcto Cliente` ➡️ `- % Dcto Monto` (si no hay volumen) ➡️ `- % Dcto Volumen`.

---

## 📖 4. Explicación de Uso

Para usuarios funcionales e implementadores, el flujo de trabajo es el siguiente:

1.  **Configuración Previa:** Asegúrese de que los productos tengan definidos sus cortes de volumen (`x_cant_corte_01` al `04`) y que las marcas tengan establecidos sus montos mínimos de corte (`x_corte`).
2.  **Creación de Presupuesto:** Al agregar líneas de pedido, el sistema detectará automáticamente el precio de la tarifa.
3.  **Cálculo Automático:** A medida que agregue productos de la misma marca o aumente cantidades, observará que los campos de descuento se actualizan. 
4.  **Validación Manual:** El botón **"Aplicar Descuentos"** en el encabezado del pedido fuerza un recalculo general de toda la cascada y marca el campo `descuentos_validados` como verdadero.
5.  **Confirmación:** Al confirmar el pedido (`action_confirm`), el sistema realiza una última verificación de los descuentos para asegurar que los precios finales coincidan con las reglas de negocio vigentes en ese momento.

---
*Desarrollado con estándares de alta calidad para Casagri.*