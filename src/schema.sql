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

-- Track C: Live Order Tracking. New 1:1 tables instead of new columns, so the baseline
-- statements above stay unchanged (ALTER TABLE ... ADD COLUMN would fail on the second run).

-- One row per restaurant (1:1 with restaurants)
CREATE TABLE IF NOT EXISTS restaurant_locations (
    restaurant_id INTEGER PRIMARY KEY REFERENCES restaurants (id),
    lat           REAL    NOT NULL,
    lng           REAL    NOT NULL
);

-- One row per order (1:1 with orders)
CREATE TABLE IF NOT EXISTS order_tracking (
    order_id             INTEGER PRIMARY KEY REFERENCES orders (id),
    delivery_lat         REAL    NULL,
    delivery_lng         REAL    NULL,
    estimated_arrival_at TEXT    NULL  -- ISO 8601 UTC, NULL once terminal
);

-- One row per status the order has entered; never edited or deleted
CREATE TABLE IF NOT EXISTS order_status_history (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id   INTEGER NOT NULL REFERENCES orders (id),
    status     TEXT    NOT NULL CHECK (status IN
                 ('PLACED', 'PREPARING', 'READY', 'PICKED_UP', 'DELIVERED', 'CANCELLED')),
    changed_at TEXT    NOT NULL  -- ISO 8601 UTC
);

CREATE INDEX IF NOT EXISTS idx_status_history_order ON order_status_history (order_id, id);
