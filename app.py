
from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash, abort
)

from database import init_db, get_db_connection
from werkzeug.security import check_password_hash
from functools import wraps
from pathlib import Path
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from contextlib import closing

import sqlite3
import secrets
import hmac
import hashlib


# ==========================================
# IMPORT APPLICATION MODULES
# ==========================================

from billing import register_billing_routes
from customers import register_customer_routes
from suppliers import register_supplier_routes
from reports import register_report_routes
from employees import register_employee_routes
from settings import register_settings_routes
from demo import register_demo_routes

# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent

secret_key_path = BASE_DIR / ".secret_key"

if (
    not secret_key_path.exists()
    or not secret_key_path.read_text().strip()
):

    secret_key_path.write_text(
        secrets.token_hex(32)
    )

app.secret_key = secret_key_path.read_text().strip()


# ==========================================
# SESSION SECURITY - PHASE 10
# ==========================================

app.config["SESSION_COOKIE_HTTPONLY"] = True

app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=8)

app.config["SESSION_REFRESH_EACH_REQUEST"] = False


# ==========================================
# INITIALIZE DATABASE
# ==========================================

init_db()


# ==========================================
# CSRF PROTECTION
# ==========================================

def csrf_token():

    if "csrf_token" not in session:

        session["csrf_token"] = secrets.token_hex(32)

    return session["csrf_token"]


app.jinja_env.globals["csrf_token"] = csrf_token


# ==========================================
# VALIDATE EMPLOYEE SESSION - STEP 13
# ==========================================

@app.before_request
def validate_employee_session():

    if request.endpoint == "static":
        return

    user_id = session.get("user_id")

    if user_id is None:
        return

    with closing(get_db_connection()) as conn:

        user = conn.execute("""
            SELECT
                user_id,
                full_name,
                username,
                password,
                role

            FROM users

            WHERE user_id = ?

        """, (user_id,)).fetchone()

    if not user:

        session.clear()

        return redirect(url_for("login"))

    current_version = hashlib.sha256(
        user["password"].encode("utf-8")
    ).hexdigest()

    saved_version = session.get("auth_version", "")

    if not hmac.compare_digest(
        current_version,
        saved_version
    ):

        session.clear()

        flash(
            "Your session has expired. Please log in again.",
            "error"
        )

        return redirect(url_for("login"))

    # Update employee permissions when changed

    for field in ("role", "full_name", "username"):

        if session.get(field) != user[field]:

            session[field] = user[field]


# ==========================================
# PROTECT POST REQUESTS
# ==========================================

@app.before_request
def protect_forms():

    if request.method == "POST":

        token = session.get("csrf_token", "")

        submitted = request.form.get(
            "csrf_token", ""
        )

        if not token or not hmac.compare_digest(
            token.encode("utf-8"),
            submitted.encode("utf-8")
        ):

            abort(400)


# ==========================================
# AUTHENTICATION DECORATORS
# ==========================================

def login_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:

            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


def admin_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:

            return redirect(url_for("login"))

        if session.get("role") != "admin":

            abort(403)

        return function(*args, **kwargs)

    return wrapper


# ==========================================
# MONEY MANAGEMENT
# ==========================================

def money_to_cents(value):

    try:

        amount = Decimal(value)

        if not amount.is_finite():

            raise ValueError("Invalid price.")

        if (
            amount < 0
            or amount > Decimal("999999999.99")
        ):

            raise ValueError(
                "Price is outside the allowed range."
            )

        cents = amount * 100

        if cents != cents.to_integral_value():

            raise ValueError(
                "Prices can contain only two decimal places."
            )

        return int(cents)

    except InvalidOperation:

        raise ValueError(
            "Please enter a valid price."
        )


@app.template_filter("money")
def format_money(value):

    return f"Rs. {Decimal(value) / 100:,.2f}"


# ==========================================
# PRODUCT VALIDATION
# ==========================================

def validate_product(form):

    name = form.get(
        "product_name", ""
    ).strip()

    barcode = form.get(
        "barcode", ""
    ).strip()

    if not name or not barcode:

        raise ValueError(
            "Product name and barcode are required."
        )

    if len(name) > 150 or len(barcode) > 50:

        raise ValueError(
            "Product name or barcode is too long."
        )

    try:

        category_id = int(
            form.get("category_id", "")
        )

        reorder_level = int(
            form.get("reorder_level", "10")
        )

    except ValueError:

        raise ValueError(
            "Select a category and enter a valid reorder level."
        )

    if reorder_level < 0 or reorder_level > 1000000:

        raise ValueError(
            "Invalid reorder level."
        )

    purchase_price = money_to_cents(
        form.get("purchase_price", "")
    )

    selling_price = money_to_cents(
        form.get("selling_price", "")
    )

    expiry_date = form.get(
        "expiry_date", ""
    ).strip()

    if expiry_date:

        try:

            expiry_date = datetime.strptime(
                expiry_date,
                "%Y-%m-%d"
            ).date().isoformat()

        except ValueError:

            raise ValueError(
                "Invalid expiry date."
            )

    else:

        expiry_date = None

    return (
        name,
        barcode,
        category_id,
        purchase_price,
        selling_price,
        reorder_level,
        expiry_date
    )


# ==========================================
# HOME ROUTE
# ==========================================

@app.route("/")
def home():

    if "user_id" in session:

        if session.get("role") == "admin":

            return redirect(url_for("dashboard"))

        return redirect(url_for("pos"))

    return redirect(url_for("login"))


# ==========================================
# LOGIN - UPDATED SECURITY
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if "user_id" in session:

        return redirect(url_for("home"))

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        with closing(get_db_connection()) as conn:

            user = conn.execute("""
                SELECT *
                FROM users
                WHERE username = ?

            """, (username,)).fetchone()

        if user and check_password_hash(
            user["password"],
            password
        ):

            session.clear()

            # Eight-hour session lifetime

            session.permanent = True

            session["user_id"] = user["user_id"]

            session["full_name"] = user["full_name"]

            session["username"] = user["username"]

            session["role"] = user["role"]

            # Password change detection

            session["auth_version"] = hashlib.sha256(
                user["password"].encode("utf-8")
            ).hexdigest()

            return redirect(url_for("home"))

        flash(
            "Invalid username or password.",
            "error"
        )

    return render_template("login.html")


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@app.route("/dashboard")
@admin_required
def dashboard():

    current_time = datetime.now()

    with closing(get_db_connection()) as conn:

        today_revenue = conn.execute("""
            SELECT COALESCE(SUM(total_amount), 0)

            FROM sales

            WHERE DATE(sale_date, 'localtime')
                = DATE('now', 'localtime')

        """).fetchone()[0]

        today_transactions = conn.execute("""
            SELECT COUNT(*)

            FROM sales

            WHERE DATE(sale_date, 'localtime')
                = DATE('now', 'localtime')

        """).fetchone()[0]

        total_products = conn.execute("""
            SELECT COUNT(*)
            FROM products

        """).fetchone()[0]

        low_stock = conn.execute("""
            SELECT COUNT(*)

            FROM products

            WHERE stock_quantity <= reorder_level

        """).fetchone()[0]

        total_customers = conn.execute("""
            SELECT COUNT(*)
            FROM customers

        """).fetchone()[0]

        total_suppliers = conn.execute("""
            SELECT COUNT(*)
            FROM suppliers

        """).fetchone()[0]

        recent_sales = conn.execute("""
            SELECT
                sales.*,
                users.full_name

            FROM sales

            JOIN users
                ON sales.user_id = users.user_id

            ORDER BY sales.sale_id DESC

            LIMIT 5

        """).fetchall()

        low_stock_products = conn.execute("""
            SELECT
                product_name,
                stock_quantity,
                reorder_level

            FROM products

            WHERE stock_quantity <= reorder_level

            ORDER BY stock_quantity ASC

            LIMIT 5

        """).fetchall()

        weekly_sales = []

        for i in range(6, -1, -1):

            day = current_time - timedelta(days=i)

            amount = conn.execute("""
                SELECT COALESCE(SUM(total_amount), 0)

                FROM sales

                WHERE DATE(sale_date, 'localtime') = ?

            """, (
                day.strftime("%Y-%m-%d"),
            )).fetchone()[0]

            weekly_sales.append({

                "day": day.strftime("%a"),

                "amount": amount

            })

    max_sales = max(
        (day["amount"] for day in weekly_sales),
        default=0
    )

    for day in weekly_sales:

        day["height"] = (
            day["amount"] / max_sales * 100
            if max_sales > 0 else 0
        )

    return render_template(

        "dashboard.html",

        today_revenue=today_revenue,

        today_transactions=today_transactions,

        total_products=total_products,

        low_stock=low_stock,

        total_customers=total_customers,

        total_suppliers=total_suppliers,

        recent_sales=recent_sales,

        low_stock_products=low_stock_products,

        weekly_sales=weekly_sales,

        current_date=current_time.strftime(
            "%A, %d %B %Y"
        )
    )


# ==========================================
# CATEGORY MANAGEMENT
# ==========================================

@app.route("/categories", methods=["GET", "POST"])
@admin_required
def categories():

    with closing(get_db_connection()) as conn:

        if request.method == "POST":

            name = request.form.get(
                "category_name", ""
            ).strip()

            if not name or len(name) > 100:

                flash(
                    "Enter a valid category name.",
                    "error"
                )

            else:

                try:

                    with conn:

                        existing = conn.execute("""
                            SELECT category_id

                            FROM categories

                            WHERE LOWER(category_name)
                                = LOWER(?)

                        """, (name,)).fetchone()

                        if existing:

                            raise ValueError(
                                "Category already exists."
                            )

                        conn.execute("""
                            INSERT INTO categories (
                                category_name
                            )

                            VALUES (?)

                        """, (name,))

                    flash(
                        "Category added successfully.",
                        "success"
                    )

                except (
                    sqlite3.IntegrityError,
                    ValueError
                ):

                    flash(
                        "Category already exists.",
                        "error"
                    )

            return redirect(url_for("categories"))

        category_list = conn.execute("""
            SELECT
                categories.*,

                COUNT(products.product_id)
                    AS product_count

            FROM categories

            LEFT JOIN products
                ON categories.category_id
                = products.category_id

            GROUP BY categories.category_id

            ORDER BY category_name

        """).fetchall()

    return render_template(

        "categories.html",

        categories=category_list
    )


# ==========================================
# EDIT CATEGORY
# ==========================================

@app.route(
    "/categories/<int:category_id>/edit",
    methods=["POST"]
)
@admin_required
def edit_category(category_id):

    name = request.form.get(
        "category_name", ""
    ).strip()

    if not name or len(name) > 100:

        flash(
            "Enter a valid category name.",
            "error"
        )

        return redirect(url_for("categories"))

    with closing(get_db_connection()) as conn:

        try:

            with conn:

                existing = conn.execute("""
                    SELECT category_id

                    FROM categories

                    WHERE LOWER(category_name)
                        = LOWER(?)

                    AND category_id != ?

                """, (
                    name,
                    category_id
                )).fetchone()

                if existing:

                    raise ValueError(
                        "Category already exists."
                    )

                result = conn.execute("""
                    UPDATE categories

                    SET category_name = ?

                    WHERE category_id = ?

                """, (
                    name,
                    category_id
                ))

                if result.rowcount == 0:

                    abort(404)

            flash(
                "Category updated successfully.",
                "success"
            )

        except (
            sqlite3.IntegrityError,
            ValueError
        ):

            flash(
                "Category already exists.",
                "error"
            )

    return redirect(url_for("categories"))


# ==========================================
# DELETE CATEGORY
# ==========================================

@app.route(
    "/categories/<int:category_id>/delete",
    methods=["POST"]
)
@admin_required
def delete_category(category_id):

    with closing(get_db_connection()) as conn:

        try:

            with conn:

                result = conn.execute("""
                    DELETE FROM categories

                    WHERE category_id = ?

                    AND NOT EXISTS (

                        SELECT 1

                        FROM products

                        WHERE products.category_id
                            = categories.category_id
                    )

                """, (category_id,))

                if result.rowcount:

                    flash(
                        "Category deleted successfully.",
                        "success"
                    )

                else:

                    flash(
                        "Category is in use or does not exist.",
                        "error"
                    )

        except sqlite3.IntegrityError:

            flash(
                "Category is currently in use.",
                "error"
            )

    return redirect(url_for("categories"))


# ==========================================
# PRODUCT MANAGEMENT
# ==========================================

@app.route("/products")
@admin_required
def products():

    search = request.args.get(
        "search", ""
    ).strip()

    category = request.args.get(
        "category", ""
    )

    query = """
        SELECT
            products.*,
            categories.category_name

        FROM products

        LEFT JOIN categories
            ON products.category_id
            = categories.category_id

        WHERE 1 = 1
    """

    parameters = []

    if search:

        query += """
            AND (
                products.product_name LIKE ?
                OR products.barcode LIKE ?
            )
        """

        parameters.extend([
            f"%{search}%",
            f"%{search}%"
        ])

    if category:

        try:

            category_id = int(category)

        except ValueError:

            abort(400)

        query += """
            AND products.category_id = ?
        """

        parameters.append(category_id)

    query += """
        ORDER BY products.product_id DESC
    """

    with closing(get_db_connection()) as conn:

        product_list = conn.execute(
            query,
            parameters
        ).fetchall()

        category_list = conn.execute("""
            SELECT *

            FROM categories

            ORDER BY category_name

        """).fetchall()

        total_products = conn.execute("""
            SELECT COUNT(*)
            FROM products

        """).fetchone()[0]

        low_stock = conn.execute("""
            SELECT COUNT(*)

            FROM products

            WHERE stock_quantity <= reorder_level

        """).fetchone()[0]

    return render_template(

        "products.html",

        products=product_list,

        categories=category_list,

        search=search,

        selected_category=category,

        total_products=total_products,

        low_stock=low_stock
    )


# ==========================================
# ADD PRODUCT
# ==========================================

@app.route(
    "/products/add",
    methods=["GET", "POST"]
)
@admin_required
def add_product():

    form_data = {}

    with closing(get_db_connection()) as conn:

        category_list = conn.execute("""
            SELECT *

            FROM categories

            ORDER BY category_name

        """).fetchall()

        if request.method == "POST":

            form_data = request.form.to_dict()

            try:

                values = validate_product(
                    request.form
                )

                with conn:

                    conn.execute("""
                        INSERT INTO products (

                            product_name,
                            barcode,
                            category_id,
                            purchase_price,
                            selling_price,
                            reorder_level,
                            expiry_date,
                            stock_quantity
                        )

                        VALUES (?, ?, ?, ?, ?, ?, ?, 0)

                    """, values)

                flash(
                    "Product added successfully.",
                    "success"
                )

                return redirect(url_for("products"))

            except ValueError as error:

                flash(str(error), "error")

            except sqlite3.IntegrityError:

                flash(
                    "Barcode already exists or category is invalid.",
                    "error"
                )

    return render_template(

        "product_form.html",

        page_title="Add Product",

        categories=category_list,

        form=form_data
    )


# ==========================================
# EDIT PRODUCT
# ==========================================

@app.route(
    "/products/<int:product_id>/edit",
    methods=["GET", "POST"]
)
@admin_required
def edit_product(product_id):

    with closing(get_db_connection()) as conn:

        product = conn.execute("""
            SELECT *

            FROM products

            WHERE product_id = ?

        """, (product_id,)).fetchone()

        if not product:

            abort(404)

        category_list = conn.execute("""
            SELECT *

            FROM categories

            ORDER BY category_name

        """).fetchall()

        form_data = dict(product)

        form_data["purchase_price"] = (
            f"{Decimal(product['purchase_price']) / 100:.2f}"
        )

        form_data["selling_price"] = (
            f"{Decimal(product['selling_price']) / 100:.2f}"
        )

        if request.method == "POST":

            form_data = request.form.to_dict()

            try:

                values = validate_product(
                    request.form
                )

                with conn:

                    conn.execute("""
                        UPDATE products

                        SET
                            product_name = ?,
                            barcode = ?,
                            category_id = ?,
                            purchase_price = ?,
                            selling_price = ?,
                            reorder_level = ?,
                            expiry_date = ?

                        WHERE product_id = ?

                    """, values + (product_id,))

                flash(
                    "Product updated successfully.",
                    "success"
                )

                return redirect(url_for("products"))

            except ValueError as error:

                flash(str(error), "error")

            except sqlite3.IntegrityError:

                flash(
                    "Barcode already exists or category is invalid.",
                    "error"
                )

    return render_template(

        "product_form.html",

        page_title="Edit Product",

        categories=category_list,

        form=form_data
    )


# ==========================================
# DELETE PRODUCT
# ==========================================

@app.route(
    "/products/<int:product_id>/delete",
    methods=["POST"]
)
@admin_required
def delete_product(product_id):

    if request.form.get("confirm_delete") != "yes":

        flash(
            "Please confirm the deletion.",
            "error"
        )

        return redirect(url_for("products"))

    with closing(get_db_connection()) as conn:

        try:

            with conn:

                result = conn.execute("""
                    DELETE FROM products

                    WHERE product_id = ?

                    AND stock_quantity = 0

                    AND NOT EXISTS (

                        SELECT 1

                        FROM sale_items

                        WHERE sale_items.product_id
                            = products.product_id
                    )

                    AND NOT EXISTS (

                        SELECT 1

                        FROM stock_movements

                        WHERE stock_movements.product_id
                            = products.product_id
                    )

                """, (product_id,))

                if result.rowcount:

                    flash(
                        "Product deleted successfully.",
                        "success"
                    )

                else:

                    flash(
                        "Cannot delete a product with stock or transaction history.",
                        "error"
                    )

        except sqlite3.IntegrityError:

            flash(
                "This product is currently in use.",
                "error"
            )

    return redirect(url_for("products"))


# ==========================================
# INVENTORY MANAGEMENT
# ==========================================

@app.route("/inventory")
@admin_required
def inventory():

    search = request.args.get(
        "search", ""
    ).strip()

    status = request.args.get(
        "status", ""
    )

    today = datetime.now().date().isoformat()

    expiry_limit = (
        datetime.now().date()
        + timedelta(days=30)
    ).isoformat()

    query = """
        SELECT
            products.*,
            categories.category_name

        FROM products

        LEFT JOIN categories
            ON products.category_id
            = categories.category_id

        WHERE 1 = 1
    """

    parameters = []

    if search:

        query += """
            AND (
                products.product_name LIKE ?
                OR products.barcode LIKE ?
            )
        """

        parameters.extend([
            f"%{search}%",
            f"%{search}%"
        ])

    if status == "low":

        query += """
            AND stock_quantity > 0
            AND stock_quantity <= reorder_level
        """

    elif status == "out":

        query += """
            AND stock_quantity = 0
        """

    elif status == "available":

        query += """
            AND stock_quantity > reorder_level
        """

    elif status == "expired":

        query += """
            AND stock_quantity > 0

            AND expiry_date IS NOT NULL

            AND DATE(expiry_date) < ?
        """

        parameters.append(today)

    elif status == "expiring":

        query += """
            AND stock_quantity > 0

            AND DATE(expiry_date)
                BETWEEN ? AND ?
        """

        parameters.extend([
            today,
            expiry_limit
        ])

    query += """
        ORDER BY product_name
    """

    with closing(get_db_connection()) as conn:

        inventory_products = conn.execute(
            query,
            parameters
        ).fetchall()

        statistics = conn.execute("""
            SELECT

                COALESCE(
                    SUM(stock_quantity), 0
                ) AS total_units,

                COALESCE(
                    SUM(stock_quantity * purchase_price),
                    0
                ) AS inventory_cost,

                COALESCE(
                    SUM(stock_quantity * selling_price),
                    0
                ) AS potential_sales,

                COUNT(
                    CASE
                        WHEN stock_quantity > 0
                        AND stock_quantity <= reorder_level
                        THEN 1
                    END
                ) AS low_stock,

                COUNT(
                    CASE
                        WHEN stock_quantity = 0
                        THEN 1
                    END
                ) AS out_of_stock

            FROM products

        """).fetchone()

        expired_count = conn.execute("""
            SELECT COUNT(*)

            FROM products

            WHERE stock_quantity > 0

            AND DATE(expiry_date) < ?

        """, (today,)).fetchone()[0]

        expiring_count = conn.execute("""
            SELECT COUNT(*)

            FROM products

            WHERE stock_quantity > 0

            AND DATE(expiry_date)
                BETWEEN ? AND ?

        """, (
            today,
            expiry_limit
        )).fetchone()[0]

        recent_movements = conn.execute("""
            SELECT

                stock_movements.*,

                products.product_name,

                products.barcode,

                DATETIME(movement_date, 'localtime')
                    AS local_date

            FROM stock_movements

            JOIN products
                ON stock_movements.product_id
                = products.product_id

            ORDER BY movement_id DESC

            LIMIT 5

        """).fetchall()

    return render_template(

        "inventory.html",

        products=inventory_products,

        stats=statistics,

        expired_count=expired_count,

        expiring_count=expiring_count,

        recent_movements=recent_movements,

        search=search,

        selected_status=status,

        today=today,

        expiry_limit=expiry_limit
    )


# ==========================================
# STOCK IN AND STOCK OUT
# ==========================================

@app.route(
    "/inventory/<int:product_id>/<movement_type>",
    methods=["GET", "POST"]
)
@admin_required
def update_stock(product_id, movement_type):

    movement_type = movement_type.upper()

    if movement_type not in ("IN", "OUT"):

        abort(404)

    form_data = {}

    with closing(get_db_connection()) as conn:

        product = conn.execute("""
            SELECT *

            FROM products

            WHERE product_id = ?

        """, (product_id,)).fetchone()

        if not product:

            abort(404)

        if request.method == "POST":

            form_data = request.form.to_dict()

            try:

                quantity = int(
                    request.form.get("quantity", "")
                )

                reason = request.form.get(
                    "reason", ""
                ).strip()

                if quantity <= 0 or quantity > 1000000:

                    raise ValueError(
                        "Enter a valid positive stock quantity."
                    )

                if not reason or len(reason) > 250:

                    raise ValueError(
                        "Enter a reason of up to 250 characters."
                    )

                with conn:

                    if movement_type == "IN":

                        result = conn.execute("""
                            UPDATE products

                            SET stock_quantity =
                                stock_quantity + ?

                            WHERE product_id = ?

                            AND stock_quantity + ?
                                <= 1000000

                        """, (
                            quantity,
                            product_id,
                            quantity
                        ))

                    else:

                        result = conn.execute("""
                            UPDATE products

                            SET stock_quantity =
                                stock_quantity - ?

                            WHERE product_id = ?

                            AND stock_quantity >= ?

                        """, (
                            quantity,
                            product_id,
                            quantity
                        ))

                    if result.rowcount != 1:

                        raise ValueError(
                            "Insufficient stock, stock limit exceeded, or product unavailable."
                        )

                    conn.execute("""
                        INSERT INTO stock_movements (

                            product_id,
                            movement_type,
                            quantity,
                            reason
                        )

                        VALUES (?, ?, ?, ?)

                    """, (
                        product_id,
                        movement_type,
                        quantity,
                        reason
                    ))

                flash(
                    f"Stock {movement_type} recorded successfully.",
                    "success"
                )

                return redirect(url_for("inventory"))

            except ValueError as error:

                flash(str(error), "error")

            except sqlite3.Error:

                app.logger.exception(
                    "Stock update failed"
                )

                flash(
                    "Stock update failed. No changes were saved.",
                    "error"
                )

            product = conn.execute("""
                SELECT *

                FROM products

                WHERE product_id = ?

            """, (product_id,)).fetchone()

            if not product:

                abort(404)

    return render_template(

        "stock_form.html",

        product=product,

        movement_type=movement_type,

        form=form_data
    )


# ==========================================
# STOCK MOVEMENT HISTORY
# ==========================================

@app.route("/inventory/history")
@admin_required
def stock_history():

    search = request.args.get(
        "search", ""
    ).strip()

    movement_type = request.args.get(
        "type", ""
    )

    date_from = request.args.get(
        "date_from", ""
    )

    date_to = request.args.get(
        "date_to", ""
    )

    for date_value in (date_from, date_to):

        if date_value:

            try:

                datetime.strptime(
                    date_value,
                    "%Y-%m-%d"
                )

            except ValueError:

                abort(400)

    if date_from and date_to and date_from > date_to:

        flash(
            "Invalid date range.",
            "error"
        )

        return redirect(url_for("stock_history"))

    query = """
        SELECT

            stock_movements.*,

            products.product_name,

            products.barcode,

            DATETIME(movement_date, 'localtime')
                AS local_date

        FROM stock_movements

        JOIN products
            ON stock_movements.product_id
            = products.product_id

        WHERE 1 = 1
    """

    parameters = []

    if search:

        query += """
            AND (
                products.product_name LIKE ?
                OR products.barcode LIKE ?
            )
        """

        parameters.extend([
            f"%{search}%",
            f"%{search}%"
        ])

    if movement_type in ("IN", "OUT"):

        query += """
            AND movement_type = ?
        """

        parameters.append(movement_type)

    if date_from:

        query += """
            AND DATE(movement_date, 'localtime') >= ?
        """

        parameters.append(date_from)

    if date_to:

        query += """
            AND DATE(movement_date, 'localtime') <= ?
        """

        parameters.append(date_to)

    query += """
        ORDER BY movement_id DESC
    """

    with closing(get_db_connection()) as conn:

        movements = conn.execute(
            query,
            parameters
        ).fetchall()

    total_in = sum(

        row["quantity"]

        for row in movements

        if row["movement_type"] == "IN"
    )

    total_out = sum(

        row["quantity"]

        for row in movements

        if row["movement_type"] == "OUT"
    )

    return render_template(

        "stock_history.html",

        movements=movements,

        total_in=total_in,

        total_out=total_out,

        search=search,

        selected_type=movement_type,

        date_from=date_from,

        date_to=date_to
    )


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    session.clear()

    flash(
        "You have been logged out successfully.",
        "success"
    )

    return redirect(url_for("login"))


# ==========================================
# CUSTOM ERROR PAGES - PHASE 10
# ==========================================

def render_error(code, title, message):

    template_path = BASE_DIR / "templates" / "error.html"

    # Fallback until Step 17 is completed

    if (
        not template_path.exists()
        or not template_path.read_text(
            encoding="utf-8"
        ).strip()
    ):

        return f"{code} - {title}: {message}", code

    return render_template(

        "error.html",

        code=code,

        title=title,

        message=message

    ), code


@app.errorhandler(400)
def bad_request(error):

    return render_error(

        400,

        "Invalid Request",

        "Your request could not be processed. "
        "Please refresh the page and try again."
    )


@app.errorhandler(403)
def forbidden(error):

    return render_error(

        403,

        "Access Denied",

        "You do not have permission to access this page."
    )


@app.errorhandler(404)
def page_not_found(error):

    return render_error(

        404,

        "Page Not Found",

        "The requested page does not exist."
    )


@app.errorhandler(500)
def internal_error(error):

    return render_error(

        500,

        "Something Went Wrong",

        "An unexpected error occurred. "
        "Please contact the system administrator."
    )


# ==========================================
# REGISTER APPLICATION MODULES
# ==========================================

# Phase 7 - POS Billing

register_billing_routes(
    app,
    login_required,
    admin_required,
    money_to_cents
)


# Phase 8 - Customer Management

register_customer_routes(
    app,
    admin_required
)


# Phase 8 - Supplier Management

register_supplier_routes(
    app,
    admin_required
)


# Phase 9 - Sales Reports

register_report_routes(
    app,
    admin_required
)


# Phase 10 - Employee Management

register_employee_routes(
    app,
    admin_required
)


# Phase 10 - System Settings

register_settings_routes(
    app,
    admin_required
)

# ==========================================
# PUBLIC DEMO MODE
# ==========================================

register_demo_routes(app)

# ==========================================
# START APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(debug=False)
