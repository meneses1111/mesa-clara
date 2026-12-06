CREATE TABLE dish (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL
);

CREATE TABLE sale_order (
    id INTEGER PRIMARY KEY,
    placed_at TIMESTAMPTZ NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('completed', 'void')),
    channel TEXT NOT NULL CHECK (channel IN ('room', 'delivery', 'pickup')),
    declared_cop INTEGER NOT NULL CHECK (declared_cop >= 0)
);

CREATE INDEX sale_order_placed ON sale_order (placed_at, channel, id);

CREATE TABLE sale_line (
    order_id INTEGER NOT NULL REFERENCES sale_order (id),
    line_number INTEGER NOT NULL CHECK (line_number > 0),
    dish_id INTEGER NOT NULL REFERENCES dish (id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_cop INTEGER NOT NULL CHECK (unit_cop >= 0),
    PRIMARY KEY (order_id, line_number)
);
