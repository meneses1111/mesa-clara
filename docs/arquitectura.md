# Arquitectura y reglas del informe

```mermaid
flowchart LR
    UI["Panel Vue"] -->|"Fechas, canal y orden"| API["API FastAPI"]
    API -->|"Consultas parametrizadas"| DB[("PostgreSQL")]
    API -->|"Resumen, detalle o CSV"| UI
```

`sale_order` guarda el importe declarado, el estado, el canal y la fecha del pedido. `sale_line` guarda el precio unitario histórico y la cantidad por plato. `dish` contiene los nombres y categorías.

```mermaid
erDiagram
    SALE_ORDER ||--o{ SALE_LINE : contiene
    DISH ||--o{ SALE_LINE : identifica
```

- El rango empieza a las 00:00 de la fecha inicial y termina justo antes de las 00:00 del día posterior a la fecha final. PostgreSQL interpreta ambos límites en `America/Bogota`.
- El total de ventas suma los importes declarados de pedidos finalizados. El ticket promedio divide ese total por los pedidos finalizados y redondea al peso.
- El ranking y el monto por renglones suman cantidad por precio histórico. El CSV ejecuta la misma consulta y orden del ranking.
- La diferencia de un pedido es el importe declarado menos la suma de sus renglones. El indicador cuenta pedidos con diferencias antes de sumar el importe neto, de modo que importes de signo opuesto no oculten un problema.
- Los importes se almacenan en pesos enteros. Los cálculos del resumen, la serie diaria, el ranking y el listado comparten filtros y una instantánea de lectura en PostgreSQL. El listado presenta hasta 50 pedidos y prioriza los que tienen diferencias.
