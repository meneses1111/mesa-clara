INSERT INTO dish (id, name, category) VALUES
    (1, 'Bandeja paisa', 'Platos fuertes'),
    (2, 'Arroz con pollo', 'Platos fuertes'),
    (3, 'Sancocho de gallina', 'Platos fuertes'),
    (4, 'Arepa con queso', 'Entradas'),
    (5, 'Patacones con hogao', 'Entradas'),
    (6, 'Limonada de panela', 'Bebidas'),
    (7, 'Jugo de maracuyá', 'Bebidas'),
    (8, 'Postre de tres leches', 'Postres');

CREATE TEMP TABLE demo_menu (id, price) ON COMMIT DROP AS VALUES
    (1, 36000), (2, 26000), (3, 32000), (4, 11000),
    (5, 14000), (6, 8000), (7, 9500), (8, 12000);

INSERT INTO sale_order (id, placed_at, status, channel, declared_cop)
SELECT 1000 + day_num * 20 + slot,
       (DATE '2026-11-01' + day_num + TIME '11:30' + slot * INTERVAL '26 minutes')
            AT TIME ZONE 'America/Bogota',
       CASE WHEN (day_num * 3 + slot) % 19 = 0 THEN 'void' ELSE 'completed' END,
       (ARRAY['room', 'room', 'delivery', 'pickup'])[1 + ((day_num + slot * 3) % 4)],
       0
FROM generate_series(0, 29) AS days(day_num)
CROSS JOIN LATERAL generate_series(1, 5 + ((day_num * 7 + 3) % 10)) AS slots(slot);

INSERT INTO sale_line (order_id, line_number, dish_id, quantity, unit_cop)
SELECT o.id, item.n, menu.id, item.quantity, menu.price
FROM sale_order o
CROSS JOIN LATERAL (VALUES
    (1, 1 + ((o.id / 2) % 3), 1 + o.id % 3),
    (2, 6 + ((o.id / 3) % 2), 1 + o.id % 4),
    (3, CASE WHEN o.id % 3 = 0 THEN 8 ELSE 4 + o.id % 2 END, 1 + o.id % 2)
) AS item(n, dish_id, quantity)
JOIN demo_menu menu ON menu.id = item.dish_id
WHERE item.n <= 2 OR o.id % 5 <> 0;

UPDATE sale_order o SET declared_cop = totals.cop
    + CASE o.id WHEN 1543 THEN 4500 WHEN 1563 THEN -4500 WHEN 1584 THEN 2000 ELSE 0 END
FROM (
    SELECT order_id, sum(quantity * unit_cop)::integer AS cop
    FROM sale_line GROUP BY order_id
) totals
WHERE o.id = totals.order_id;
