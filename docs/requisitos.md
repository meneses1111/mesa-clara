# Requisitos de la primera entrega

Una persona encargada del restaurante necesita saber cuánto vendió durante un periodo, qué platos explican ese total y qué pedidos requieren revisión.

| Requisito | Criterio de aceptación |
| --- | --- |
| Resumen de ventas | El rango de fechas incluye ambos extremos según la hora de Colombia. El panel muestra ventas, pedidos finalizados y ticket promedio. Los pedidos anulados quedan fuera de las ventas. |
| Ranking de platos | El ranking agrupa unidades e ingresos por plato. Puede ordenarse por cualquiera de esas dos medidas y descarga el mismo conjunto filtrado en CSV. |
| Conciliación | Se comparan los totales de cabecera y renglones de cada pedido. El panel indica la diferencia, cuántos pedidos requieren revisión y qué renglones explican cada caso. |
| Demostración | La base incluye pedidos ficticios con y sin diferencias. La demostración funciona con una base PostgreSQL independiente. |
| Verificación | Pruebas con PostgreSQL cubren anulaciones, límites de fecha y diferencias que se compensan. Un navegador reproduce el flujo del panel y verifica el diseño móvil. |
