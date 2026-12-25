from flask import Flask, render_template, request, redirect
from datetime import datetime
import sqlite3
from apscheduler.schedulers.background import BackgroundScheduler

from models import (
    get_customers,
    get_menu_items,
    get_bookings,
    get_restaurant_tables,
    get_orders,
    get_order_items,
    get_bills,
    get_users,
    get_db_connection
)

app = Flask(__name__)


# Booking Reminder Function
def check_booking_reminders():

    db = get_db_connection()
    cursor = db.cursor()

    try:
        cursor.execute("""
            SELECT b.booking_id, c.name,
                   b.booking_date, b.booking_time
            FROM bookings b
            JOIN customers c
            ON b.customer_id = c.customer_id
            WHERE b.reminder_sent = 0
            AND datetime(b.booking_date || ' ' || b.booking_time)
                BETWEEN datetime('now', 'localtime')
                AND datetime('now', 'localtime', '+24 hours')
            AND b.status = 'Booked'
        """)

        reminders = cursor.fetchall()

        for booking in reminders:
            print(
                "BOOKING REMINDER:",
                booking['name'],
                booking['booking_date'],
                booking['booking_time']
            )

            cursor.execute("""
                UPDATE bookings
                SET reminder_sent = 1
                WHERE booking_id = ?
            """, (booking['booking_id'],))

        db.commit()

    finally:
        cursor.close()
        db.close()


# Admin Page
@app.route('/admin')
def admin():

    customers = get_customers()
    menu_items = get_menu_items()
    bookings = get_bookings()
    orders = get_orders()
    bills = get_bills()

    db = get_db_connection()
    cursor = db.cursor()

    try:
        cursor.execute("""
            SELECT b.booking_id, c.name,
                   b.booking_date, b.booking_time,
                   b.guests, rt.table_number
            FROM bookings b
            JOIN customers c
                ON b.customer_id = c.customer_id
            JOIN restaurant_tables rt
                ON b.table_id = rt.table_id
            WHERE b.reminder_sent = 1
            AND datetime(b.booking_date || ' ' || b.booking_time)
                BETWEEN datetime('now', 'localtime')
                AND datetime('now', 'localtime', '+24 hours')
            AND b.status = 'Booked'
            ORDER BY b.booking_date, b.booking_time
        """)

        reminders = cursor.fetchall()

    finally:
        cursor.close()
        db.close()

    return render_template(
        'admin.html',
        total_customers=len(customers),
        total_menu_items=len(menu_items),
        total_bookings=len(bookings),
        total_orders=len(orders),
        total_bills=len(bills),
        reminders=reminders
    )


# Home Page
@app.route('/')
def home():
    return render_template('index.html')


# Menu Page
@app.route('/menu')
def menu():

    db = get_db_connection()
    cursor = db.cursor()

    try:
        cursor.execute("""
            SELECT item_id, item_name, category, price, availability
            FROM menu_items
            ORDER BY category, item_name
        """)

        menu_items = cursor.fetchall()

        return render_template(
            'menu.html',
            menu_items=menu_items
        )

    finally:
        cursor.close()
        db.close()


# Tables Page
@app.route('/tables')
def tables():

    db = get_db_connection()
    cursor = db.cursor()

    try:
        cursor.execute("""
            SELECT table_id, table_number, capacity, status
            FROM restaurant_tables
            ORDER BY table_number
        """)

        tables = cursor.fetchall()

        return render_template(
            'tables.html',
            tables=tables
        )

    finally:
        cursor.close()
        db.close()


# Orders Page
@app.route('/orders', methods=['GET', 'POST'])
def orders():

    db = get_db_connection()
    cursor = db.cursor()

    try:

        if request.method == 'POST':

            customer_name = request.form['customer_name']
            table_number = int(request.form['table_id'])
            item_id = int(request.form['item_id'])
            quantity = int(request.form['quantity'])

            if quantity < 1:
                return "Quantity must be at least 1."

            # Find Customer
            cursor.execute("""
                SELECT customer_id
                FROM customers
                WHERE name = ?
                LIMIT 1
            """, (customer_name,))

            customer = cursor.fetchone()

            if customer is None:
                return "Customer not found. Please book a table first."

            customer_id = customer['customer_id']

            # Find Table ID
            cursor.execute("""
                SELECT table_id
                FROM restaurant_tables
                WHERE table_number = ?
            """, (table_number,))

            table = cursor.fetchone()

            if table is None:
                return "Invalid table number."

            table_id = table['table_id']

            # Get Food Item Price
            cursor.execute("""
                SELECT price
                FROM menu_items
                WHERE item_id = ?
                AND availability = 1
            """, (item_id,))

            item = cursor.fetchone()

            if item is None:
                return "Food item is not available."

            price = item['price']

            # Create Order
            cursor.execute("""
                INSERT INTO orders
                (customer_id, table_id, status)
                VALUES (?, ?, ?)
            """, (customer_id, table_id, 'Pending'))

            order_id = cursor.lastrowid

            # Save Order Item
            cursor.execute("""
                INSERT INTO order_items
                (order_id, item_id, quantity, price)
                VALUES (?, ?, ?, ?)
            """, (order_id, item_id, quantity, price))

            db.commit()

            return redirect('/orders')

        # Display Available Menu Items
        cursor.execute("""
            SELECT item_id, item_name
            FROM menu_items
            WHERE availability = 1
            ORDER BY item_name
        """)

        menu_items = cursor.fetchall()

        # Display Order History
        cursor.execute("""
            SELECT
                o.order_id,
                c.name AS customer_name,
                rt.table_number,
                mi.item_name,
                oi.quantity,
                oi.price,
                o.status
            FROM orders o
            JOIN customers c
                ON o.customer_id = c.customer_id
            JOIN restaurant_tables rt
                ON o.table_id = rt.table_id
            JOIN order_items oi
                ON o.order_id = oi.order_id
            JOIN menu_items mi
                ON oi.item_id = mi.item_id
            ORDER BY o.order_id DESC
        """)

        order_history = cursor.fetchall()

        return render_template(
            'orders.html',
            menu_items=menu_items,
            order_history=order_history
        )

    except Exception as e:
        db.rollback()
        return "Order error: " + str(e)

    finally:
        cursor.close()
        db.close()


# Update Order Status
@app.route('/update_status', methods=['POST'])
def update_status():

    db = get_db_connection()
    cursor = db.cursor()

    try:
        order_id = int(request.form['order_id'])
        status = request.form['status']

        if status not in ['Pending', 'Preparing', 'Completed']:
            return "Invalid order status."

        cursor.execute("""
            UPDATE orders
            SET status = ?
            WHERE order_id = ?
        """, (status, order_id))

        db.commit()

        return redirect('/kitchen')

    except Exception as e:
        db.rollback()
        return "Status update error: " + str(e)

    finally:
        cursor.close()
        db.close()


# Kitchen Display Page
@app.route('/kitchen')
def kitchen():

    db = get_db_connection()
    cursor = db.cursor()

    try:
        cursor.execute("""
            SELECT
                o.order_id,
                c.name AS customer_name,
                rt.table_number,
                mi.item_name,
                oi.quantity,
                oi.price,
                o.status
            FROM orders o
            JOIN customers c
                ON o.customer_id = c.customer_id
            JOIN restaurant_tables rt
                ON o.table_id = rt.table_id
            JOIN order_items oi
                ON o.order_id = oi.order_id
            JOIN menu_items mi
                ON oi.item_id = mi.item_id
            ORDER BY o.order_id DESC
        """)

        orders = cursor.fetchall()

        return render_template(
            'kitchen.html',
            orders=orders
        )

    finally:
        cursor.close()
        db.close()


# Billing Page
@app.route('/billing', methods=['GET', 'POST'])
def billing():

    db = get_db_connection()
    cursor = db.cursor()

    try:
        bill = None
        payment_saved = False

        if request.method == 'POST':

            order_id = int(request.form['order_id'])

            # Get Customer and Table Details
            cursor.execute("""
                SELECT
                    o.order_id,
                    c.name AS customer_name,
                    rt.table_number
                FROM orders o
                JOIN customers c
                    ON o.customer_id = c.customer_id
                JOIN restaurant_tables rt
                    ON o.table_id = rt.table_id
                WHERE o.order_id = ?
            """, (order_id,))

            order = cursor.fetchone()

            if order is None:
                return "Order ID not found."

            # Get Ordered Food Items
            cursor.execute("""
                SELECT
                    mi.item_name,
                    oi.quantity,
                    oi.price,
                    (oi.quantity * oi.price) AS total
                FROM order_items oi
                JOIN menu_items mi
                    ON oi.item_id = mi.item_id
                WHERE oi.order_id = ?
            """, (order_id,))

            items = cursor.fetchall()

            if not items:
                return "No food items found for this order."

            grand_total = sum(item['total'] for item in items)

            bill = {
                'order_id': order['order_id'],
                'customer_name': order['customer_name'],
                'table_number': order['table_number'],
                'items': items,
                'grand_total': grand_total
            }

            # Save Payment Details
            if 'save_payment' in request.form:

                payment_method = request.form['payment_method']

                cursor.execute("""
                    INSERT INTO bills
                    (order_id, total_amount, payment_method, payment_status)
                    VALUES (?, ?, ?, ?)
                """, (
                    order_id,
                    grand_total,
                    payment_method,
                    'Paid'
                ))

                db.commit()
                payment_saved = True

        return render_template(
            'billing.html',
            bill=bill,
            payment_saved=payment_saved
        )

    except Exception as e:
        db.rollback()
        return "Billing error: " + str(e)

    finally:
        cursor.close()
        db.close()


# Booking Page
@app.route('/booking', methods=['GET', 'POST'])
def booking():

    if request.method == 'POST':

        name = request.form['customer_name']
        phone = request.form['phone']
        email = request.form['email']

        booking_date = request.form['booking_date']

        # Get 12-hour time and AM/PM
        time_input = request.form['booking_time']
        ampm = request.form['ampm']

        # Convert time to 24-hour format
        booking_time = datetime.strptime(
            time_input + " " + ampm,
            "%I:%M %p"
        ).strftime("%H:%M:%S")

        guests = int(request.form['guests'])

        db = get_db_connection()
        cursor = db.cursor()

        try:

            # Find Available Table
            cursor.execute("""
                SELECT table_id
                FROM restaurant_tables
                WHERE capacity >= ?
                AND status = 'Available'
                AND table_id NOT IN (
                    SELECT table_id
                    FROM bookings
                    WHERE booking_date = ?
                    AND booking_time = ?
                    AND status != 'Cancelled'
                )
                ORDER BY capacity
                LIMIT 1
            """, (guests, booking_date, booking_time))

            table = cursor.fetchone()

            if table is None:
                return "Sorry! No table is available."

            table_id = table['table_id']

            # Save Customer Details
            cursor.execute("""
                INSERT INTO customers
                (name, phone, email)
                VALUES (?, ?, ?)
            """, (name, phone, email))

            customer_id = cursor.lastrowid

            # Save Booking Details
            cursor.execute("""
                INSERT INTO bookings
                (customer_id, table_id, booking_date,
                 booking_time, guests, status)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                customer_id,
                table_id,
                booking_date,
                booking_time,
                guests,
                'Booked'
            ))

            # Get Table Number
            cursor.execute("""
                SELECT table_number
                FROM restaurant_tables
                WHERE table_id = ?
            """, (table_id,))

            table_result = cursor.fetchone()
            table_number = table_result['table_number']

            db.commit()

            # Display Confirmation Page
            display_time = datetime.strptime(
                booking_time,
                "%H:%M:%S"
            ).strftime("%I:%M %p")

            return render_template(
                'confirmation.html',
                name=name,
                booking_date=booking_date,
                booking_time=display_time,
                guests=guests,
                table_number=table_number
            )

        except Exception as e:
            db.rollback()
            return "Booking error: " + str(e)

        finally:
            cursor.close()
            db.close()

    return render_template('booking.html')


# Booking Reminder Scheduler
scheduler = BackgroundScheduler()

scheduler.add_job(
    func=check_booking_reminders,
    trigger='interval',
    minutes=5
)


# Sales Report Page
@app.route('/sales')
def sales():

    db = get_db_connection()
    cursor = db.cursor()

    try:
        cursor.execute("""
            SELECT
                COUNT(*) AS total_bills,
                COALESCE(SUM(total_amount), 0) AS total_sales
            FROM bills
            WHERE payment_status = 'Paid'
        """)

        summary = cursor.fetchone()

        cursor.execute("""
            SELECT
                payment_method,
                COUNT(*) AS payment_count,
                COALESCE(SUM(total_amount), 0) AS amount
            FROM bills
            WHERE payment_status = 'Paid'
            GROUP BY payment_method
        """)

        payment_summary = cursor.fetchall()

        return render_template(
            'sales.html',
            summary=summary,
            payment_summary=payment_summary
        )

    finally:
        cursor.close()
        db.close()


# Analytics Dashboard
@app.route('/analytics')
def analytics():

    db = get_db_connection()
    cursor = db.cursor()

    try:
        cursor.execute("""
            SELECT COUNT(*) AS total_orders
            FROM orders
        """)

        order_data = cursor.fetchone()

        cursor.execute("""
            SELECT COUNT(*) AS total_bookings
            FROM bookings
        """)

        booking_data = cursor.fetchone()

        cursor.execute("""
            SELECT COUNT(*) AS total_customers
            FROM customers
        """)

        customer_data = cursor.fetchone()

        cursor.execute("""
            SELECT COALESCE(SUM(total_amount), 0) AS total_revenue
            FROM bills
            WHERE payment_status = 'Paid'
        """)

        revenue_data = cursor.fetchone()

        return render_template(
            'analytics.html',
            order_data=order_data,
            booking_data=booking_data,
            customer_data=customer_data,
            revenue_data=revenue_data
        )

    finally:
        cursor.close()
        db.close()


# Run Flask Application
if __name__ == '__main__':

    scheduler.start()
    check_booking_reminders()

    app.run(
        debug=True,
        use_reloader=False
    )