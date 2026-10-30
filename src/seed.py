"""Seed data: five fictional restaurants with three menu items each, and their locations.

Ids are fixed so tests can refer to known rows.
"""

import sqlite3

# (id, name, cuisine, opens_at, closes_at, avg_prep_minutes)
RESTAURANTS = [
    (1, "Lotus Garden", "Chinese", "11:00", "22:00", 20),
    (2, "Nonna's Kitchen", "Italian", "12:00", "23:00", 25),
    (3, "Casa Verde", "Mexican", "10:00", "21:00", 15),
    (4, "Spice Route", "Indian", "11:30", "22:30", 30),
    (5, "Harbor Burger", "American", "10:00", "23:00", 12),
]

# (id, restaurant_id, name, price_cents)
MENU_ITEMS = [
    (1, 1, "Kung Pao Chicken", 1450),
    (2, 1, "Vegetable Fried Rice", 1100),
    (3, 1, "Pork Dumplings (6)", 899),
    (4, 2, "Margherita Pizza", 1600),
    (5, 2, "Spaghetti Carbonara", 1750),
    (6, 2, "Tiramisu", 850),
    (7, 3, "Carne Asada Tacos", 1295),
    (8, 3, "Chicken Burrito", 1350),
    (9, 3, "Chips and Guacamole", 699),
    (10, 4, "Butter Chicken", 1695),
    (11, 4, "Vegetable Biryani", 1495),
    (12, 4, "Garlic Naan", 399),
    (13, 5, "Classic Cheeseburger", 1199),
    (14, 5, "Sweet Potato Fries", 549),
    (15, 5, "Chocolate Milkshake", 650),
]

# (restaurant_id, lat, lng): approximate Manhattan neighborhood points, not real addresses
RESTAURANT_LOCATIONS = [
    (1, 40.7158, -73.9970),  # Chinatown
    (2, 40.7193, -73.9973),  # Little Italy
    (3, 40.7831, -73.9712),  # Upper West Side
    (4, 40.7440, -73.9822),  # Murray Hill
    (5, 40.7069, -74.0113),  # Financial District
]


def seed(conn: sqlite3.Connection) -> None:
    conn.executemany(
        "INSERT INTO restaurants (id, name, cuisine, opens_at, closes_at, avg_prep_minutes)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        RESTAURANTS,
    )
    conn.executemany(
        "INSERT INTO menu_items (id, restaurant_id, name, price_cents) VALUES (?, ?, ?, ?)",
        MENU_ITEMS,
    )
    conn.executemany(
        "INSERT INTO restaurant_locations (restaurant_id, lat, lng) VALUES (?, ?, ?)",
        RESTAURANT_LOCATIONS,
    )
