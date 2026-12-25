import sqlite3
import os


# Database connection
def get_db_connection():
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "restaurant.db")
    db = sqlite3.connect(db_path)
    db.row_factory = sqlite3.Row
    return db


# Test database connection
def test_connection():
    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("SELECT COUNT(*) FROM customers")
    print("Database connected successfully!")

    db.close()


# Get customers
def get_customers():
    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("SELECT * FROM customers")
    customers = [dict(row) for row in cursor.fetchall()]

    db.close()
    return customers


# Get menu items
def get_menu_items():
    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("SELECT * FROM menu_items")
    menu_items = [dict(row) for row in cursor.fetchall()]

    db.close()
    return menu_items


# Get bookings
def get_bookings():
    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("SELECT * FROM bookings")
    bookings = [dict(row) for row in cursor.fetchall()]

    db.close()
    return bookings


# Get restaurant tables
def get_restaurant_tables():
    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("SELECT * FROM restaurant_tables")
    tables = [dict(row) for row in cursor.fetchall()]

    db.close()
    return tables


# Get orders
def get_orders():
    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("SELECT * FROM orders")
    orders = [dict(row) for row in cursor.fetchall()]

    db.close()
    return orders


# Get order items
def get_order_items():
    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("SELECT * FROM order_items")
    order_items = [dict(row) for row in cursor.fetchall()]

    db.close()
    return order_items


# Get bills
def get_bills():
    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("SELECT * FROM bills")
    bills = [dict(row) for row in cursor.fetchall()]

    db.close()
    return bills


# Get users
def get_users():
    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("SELECT * FROM users")
    users = [dict(row) for row in cursor.fetchall()]

    db.close()
    return users


# Test all models
if __name__ == "__main__":
    test_connection()

    print("Customers:", len(get_customers()))
    print("Menu Items:", len(get_menu_items()))
    print("Bookings:", len(get_bookings()))
    print("Tables:", len(get_restaurant_tables()))
    print("Orders:", len(get_orders()))
    print("Order Items:", len(get_order_items()))
    print("Bills:", len(get_bills()))
    print("Users:", len(get_users()))

    print("All models tested successfully!")
