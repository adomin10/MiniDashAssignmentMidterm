-- MiniDash schema. Every statement is idempotent (IF NOT EXISTS), so it runs on every start.
-- Add new tables and indexes at the end; never change a statement that has already shipped.

CREATE TABLE IF NOT EXISTS restaurants (
    id               INTEGER PRIMARY KEY,
    name             TEXT    NOT NULL,
    cuisine          TEXT    NOT NULL,
    opens_at         TEXT    NOT NULL,  -- "HH:MM", restaurant local time
    closes_at        TEXT    NOT NULL,  -- "HH:MM", restaurant local time
    avg_prep_minutes INTEGER NOT NULL CHECK (avg_prep_minutes > 0)
);

CREATE TABLE IF NOT EXISTS menu_items (
    id            INTEGER PRIMARY KEY,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants (id),
    name          TEXT    NOT NULL,
    price_cents   INTEGER NOT NULL CHECK (price_cents >= 0)
);

CREATE TABLE IF NOT EXISTS orders (
    id            INTEGER PRIMARY KEY,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants (id),
    status        TEXT    NOT NULL,
    total_cents   INTEGER NOT NULL CHECK (total_cents >= 0),
    address       TEXT    NOT NULL,
    created_at    TEXT    NOT NULL  -- ISO 8601 with UTC offset
);

CREATE TABLE IF NOT EXISTS order_items (
    id               INTEGER PRIMARY KEY,
    order_id         INTEGER NOT NULL REFERENCES orders (id),
    menu_item_id     INTEGER NOT NULL REFERENCES menu_items (id),
    quantity         INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_cents INTEGER NOT NULL CHECK (unit_price_cents >= 0)  -- price at order time
);

CREATE INDEX IF NOT EXISTS idx_menu_items_restaurant ON menu_items (restaurant_id);
CREATE INDEX IF NOT EXISTS idx_order_items_order ON order_items (order_id);
