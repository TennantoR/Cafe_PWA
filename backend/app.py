from flask import Flask, request, jsonify, render_template, redirect, send_from_directory, url_for, session
import sqlite3  # Python library for working with SQLite databases
import os       # Helps build file paths that work on all systems
import html
import re
import datetime

app = Flask(__name__,
    template_folder="../templates",
    static_folder="../static"
)

app.secret_key = os.urandom(24)

app.config.update(
    SESSION_COOKIE_HTTPONLY=True, # Prevent JS access
    SESSION_COOKIE_SECURE=False, # As current local development doesnt allow effective use of HTTPS, currently using HTTP
    SESSION_COOKIE_SAMESITE='Lax' # Reduce CSRF risk
)


# Opens a connection to orders.db inside the backend folder.
def get_db_connection():
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # backend folder
    db_path = os.path.join(BASE_DIR, "orders.db")          # database path
    conn = sqlite3.connect(db_path)     # open database connection
    conn.row_factory = sqlite3.Row      # return rows like dicts
    return conn

# Home route, seen during Flask intialisation
@app.route('/')
def home():
    #session.clear()
    return render_template('index.html')

@app.route('/index')
def index():
    return render_template('index.html')

@app.route('/menu')
def menu():
    return render_template('menu.html')

@app.route('/orders')
def orders():
    return render_template('orders.html')

@app.route('/thanks')
def thanks():
    # Block forced browsing, add session validation
    if not session.get("order_complete"):
        return redirect(url_for("index"))
    else:
        #session["order_complete"] = False
        return render_template(
            "thanks.html",
            name=session.get("name"),
            time=session.get("time")
        )

@app.route('/clear-session', methods=['POST'])
def clear_session():
    session.clear()  # removes all session data
    return jsonify({"success": True})

@app.route('/service-worker.js')
def serviceWorker():
    return send_from_directory("..", "service-worker.js")

@app.route('/manifest.json')
def manifest():
    return send_from_directory("..", "manifest.json")

# Controlled error handling
@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500

# POST route to receive data from the front-end
@app.route('/feedback', methods=['POST'])
def feedback():
    data = request.get_json(force=True, silent=True) or {}  # JSON from fetch()
    message = data.get('message', '').strip()

    # Length validation
    if not message or len(message) > 200:
        return jsonify({"error": "Invalid message"}), 400

    # Escape dangerous characters
    escaped_message = html.escape(message)
    #print(f"[SERVER] Feedback received: {escaped_message}")
    # (Objects/data structures): 'message' is data app works with
    return jsonify({"response": f"Thanks for your feedback! You said: {escaped_message}"}), 201


# Test route to read customers from the database
"""
@app.route('/customers')
def get_customers():
    conn = get_db_connection()   # open database
    rows = conn.execute(
        'SELECT CustomerID, CustomerName, Email FROM Customers'
    ).fetchall()
    conn.close()

    return jsonify([dict(row) for row in rows])  # convert rows to JSON
"""

# GET route: return all menu items
@app.route('/fetchmenu', methods=['GET'])
def get_menu():
    conn = get_db_connection()   # open database using the helper
    rows = conn.execute(
        'SELECT MenuItemID, ItemName, Category, Price, Desc FROM MenuItems'
    ).fetchall()
    conn.close()

    menu = [dict(row) for row in rows]

    return jsonify({"menu": menu})

# POST route: reuse ID or create new one
@app.route('/postorders', methods=['POST'])
def create_order():
    data = request.get_json()

    customer_name  = data.get('customerName', 'Guest')
    customer_email = data.get('customerEmail')
    pickup_time    = data.get('pickupTime')
    items          = data.get('items', [])

    # Validate items structure
    if not isinstance(items, list) or len(items) == 0:
        return jsonify({"success": False}), 400
    
    if not customer_name or len(customer_name) < 2 or len(customer_name) > 256:
        return jsonify({"success": False}), 400

    if not re.match(r"^[^@]+@[^@]+\.[^@]+$", customer_email) or len(customer_email) > 256:
        return jsonify({"success": False}), 400
    
    # Time validation
    try:
        datetime.datetime.strptime(pickup_time, "%H:%M")
    except ValueError:
        return jsonify({"success": False}), 400

    for item in items:
    # Validate ID
        if not isinstance(item.get("MenuItemID"), int):
            return jsonify({"success": False}), 400

        # Validate quantity
        qty = item.get("qty", 0)
        if not isinstance(qty, int) or qty <= 0 or qty > 20:
            return jsonify({"success": False}), 400

    conn = get_db_connection()
    cur = conn.cursor()

    # Try to find an existing customer with this email
    cur.execute("SELECT CustomerID FROM Customers WHERE Email = ?", (customer_email,))
    row = cur.fetchone()

    if row:
        # Reuse existing customer
        customer_id = row["CustomerID"]
    else:
        # Insert new customer
        cur.execute(
            "INSERT INTO Customers (CustomerName, Email) VALUES (?, ?)",
            (customer_name, customer_email)
        )
        customer_id = cur.lastrowid

    # Create the order record
    cur.execute(
        "INSERT INTO Orders (CustomerID, OrderDate) VALUES (?, ?)",
        (customer_id, pickup_time)
    )
    order_id = cur.lastrowid

    # Insert each item into the OrderItems table
    for item in items:
        cur.execute(
            "INSERT INTO OrderItems (OrderID, MenuItemID, Qty) VALUES (?, ?, ?)",
            (order_id, item["MenuItemID"], item.get("qty", 1))
        )

    conn.commit()
    conn.close()

    session["order_complete"] = True
    session["name"] = customer_name
    session["time"] = pickup_time

    # Order feedback message
    return jsonify({"success": True})

if __name__ == '__main__':
    app.run(debug=False, port=5050)