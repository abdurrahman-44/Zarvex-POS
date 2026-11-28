

from flask import (
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    abort
)

from database import get_db_connection
from contextlib import closing
from datetime import datetime
from uuid import uuid4

import sqlite3
import hmac


# ==========================================
# REGISTER BILLING ROUTES
# ==========================================

def register_billing_routes(
    app,
    login_required,
    admin_required,
    money_to_cents
):

    # ======================================
    # CART MANAGEMENT HELPERS
    # ======================================

    def get_cart():

        return dict(session.get("cart", {}))


    def save_cart(cart):

        session["cart"] = cart

        # A changed cart requires a new checkout token.

        session.pop("checkout_token", None)

        session.modified = True


    def cart_details(conn):

        cart = get_cart()

        items = []

        subtotal = 0

        for product_id, quantity in cart.items():

            product = conn.execute("""

                SELECT *
                FROM products
                WHERE product_id = ?

            """, (product_id,)).fetchone()

            if not product:

                continue

            item = dict(product)

            item["quantity"] = quantity

            item["line_total"] = (
                product["selling_price"] * quantity
            )

            subtotal += item["line_total"]

            items.append(item)

        return items, subtotal


    def product_available(product):

        if not product:

            return False

        if product["stock_quantity"] <= 0:

            return False

        today = datetime.now().date().isoformat()

        if (
            product["expiry_date"]
            and product["expiry_date"] < today
        ):

            return False

        return True


    # ======================================
    # POS BILLING TERMINAL
    # ======================================

    @app.route("/pos")
    @login_required
    def pos():

        search = request.args.get(
            "search", ""
        ).strip()

        today = datetime.now().date().isoformat()

        query = """

            SELECT
                products.*,
                categories.category_name

            FROM products

            LEFT JOIN categories
                ON products.category_id
                = categories.category_id

            WHERE products.stock_quantity > 0

            AND (
                products.expiry_date IS NULL
                OR products.expiry_date = ''
                OR products.expiry_date >= ?
            )

        """

        parameters = [today]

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

        query += """

            ORDER BY products.product_name

        """

        with closing(get_db_connection()) as conn:

            products = conn.execute(
                query,
                parameters
            ).fetchall()

            cart_items, subtotal = cart_details(conn)

            customer_list = conn.execute("""

                SELECT
                    customer_id,
                    customer_name

                FROM customers

                ORDER BY customer_name

            """).fetchall()

        # Generate a unique checkout token.

        if "checkout_token" not in session:

            session["checkout_token"] = uuid4().hex

        return render_template(

            "pos.html",

            products=products,

            cart_items=cart_items,

            subtotal=subtotal,

            search=search,

            customers=customer_list

        )


    # ======================================
    # ADD PRODUCT TO CART
    # ======================================

    @app.route(
        "/pos/add/<int:product_id>",
        methods=["POST"]
    )
    @login_required
    def add_to_cart(product_id):

        with closing(get_db_connection()) as conn:

            product = conn.execute("""

                SELECT *
                FROM products
                WHERE product_id = ?

            """, (product_id,)).fetchone()

        if not product_available(product):

            flash(
                "Product is unavailable or expired.",
                "error"
            )

            return redirect(url_for("pos"))

        cart = get_cart()

        key = str(product_id)

        quantity = cart.get(key, 0) + 1

        if quantity > product["stock_quantity"]:

            flash(
                "Insufficient stock available.",
                "error"
            )

            return redirect(url_for("pos"))

        cart[key] = quantity

        save_cart(cart)

        flash(
            f"{product['product_name']} added to cart.",
            "success"
        )

        return redirect(url_for("pos"))


    # ======================================
    # BARCODE SCANNING
    # ======================================

    @app.route("/pos/scan", methods=["POST"])
    @login_required
    def scan_product():

        barcode = request.form.get(
            "barcode", ""
        ).strip()

        if not barcode:

            flash("Enter a barcode.", "error")

            return redirect(url_for("pos"))

        with closing(get_db_connection()) as conn:

            product = conn.execute("""

                SELECT *
                FROM products
                WHERE barcode = ?

            """, (barcode,)).fetchone()

        if not product:

            flash(
                "Product barcode not found.",
                "error"
            )

            return redirect(url_for("pos"))

        if not product_available(product):

            flash(
                "Product is out of stock or expired.",
                "error"
            )

            return redirect(url_for("pos"))

        cart = get_cart()

        key = str(product["product_id"])

        quantity = cart.get(key, 0) + 1

        if quantity > product["stock_quantity"]:

            flash(
                "Insufficient stock available.",
                "error"
            )

            return redirect(url_for("pos"))

        cart[key] = quantity

        save_cart(cart)

        flash(
            f"{product['product_name']} scanned successfully.",
            "success"
        )

        return redirect(url_for("pos"))


    # ======================================
    # UPDATE CART QUANTITY
    # ======================================

    @app.route(
        "/pos/update/<int:product_id>",
        methods=["POST"]
    )
    @login_required
    def update_cart(product_id):

        cart = get_cart()

        key = str(product_id)

        if key not in cart:

            flash("Product is not in the cart.", "error")

            return redirect(url_for("pos"))

        try:

            quantity = int(
                request.form.get("quantity", "")
            )

            if quantity < 0:

                raise ValueError

        except ValueError:

            flash("Invalid quantity.", "error")

            return redirect(url_for("pos"))

        if quantity == 0:

            cart.pop(key, None)

            save_cart(cart)

            return redirect(url_for("pos"))

        with closing(get_db_connection()) as conn:

            product = conn.execute("""

                SELECT *
                FROM products
                WHERE product_id = ?

            """, (product_id,)).fetchone()

        if not product_available(product):

            flash(
                "Product is unavailable or expired.",
                "error"
            )

            return redirect(url_for("pos"))

        if quantity > product["stock_quantity"]:

            flash(
                "Requested quantity exceeds available stock.",
                "error"
            )

            return redirect(url_for("pos"))

        cart[key] = quantity

        save_cart(cart)

        flash("Cart updated successfully.", "success")

        return redirect(url_for("pos"))


    # ======================================
    # REMOVE PRODUCT FROM CART
    # ======================================

    @app.route(
        "/pos/remove/<int:product_id>",
        methods=["POST"]
    )
    @login_required
    def remove_from_cart(product_id):

        cart = get_cart()

        cart.pop(str(product_id), None)

        save_cart(cart)

        flash("Product removed from cart.", "success")

        return redirect(url_for("pos"))


    # ======================================
    # CLEAR CART
    # ======================================

    @app.route("/pos/clear", methods=["POST"])
    @login_required
    def clear_cart():

        save_cart({})

        flash("Cart cleared successfully.", "success")

        return redirect(url_for("pos"))


    # ======================================
    # SECURE CHECKOUT - PHASE 10
    # ======================================

    @app.route("/pos/checkout", methods=["POST"])
    @login_required
    def checkout():

        cart = get_cart()

        if not cart:

            flash("Your cart is empty.", "error")

            return redirect(url_for("pos"))

        # ----------------------------------
        # Validate checkout token
        # ----------------------------------

        checkout_token = request.form.get(
            "checkout_token", ""
        )

        saved_token = session.get(
            "checkout_token", ""
        )

        if (
            not checkout_token
            or not saved_token
            or not hmac.compare_digest(
                checkout_token.encode("utf-8"),
                saved_token.encode("utf-8")
            )
        ):

            flash(
                "Invalid or expired checkout request. "
                "Please try again.",
                "error"
            )

            return redirect(url_for("pos"))

        # ----------------------------------
        # Validate payment method
        # ----------------------------------

        payment_method = request.form.get(
            "payment_method", ""
        )

        if payment_method not in ("Cash", "Card"):

            flash(
                "Select a valid payment method.",
                "error"
            )

            return redirect(url_for("pos"))

        # ----------------------------------
        # Validate customer selection
        # ----------------------------------

        customer_value = request.form.get(
            "customer_id", ""
        ).strip()

        customer_id = None

        if customer_value:

            try:

                customer_id = int(customer_value)

                if customer_id <= 0:

                    raise ValueError

            except ValueError:

                flash(
                    "Invalid customer selection.",
                    "error"
                )

                return redirect(url_for("pos"))

        # ----------------------------------
        # Validate payment amounts
        # ----------------------------------

        try:

            discount = money_to_cents(
                request.form.get("discount", "0") or "0"
            )

            if payment_method == "Cash":

                paid_amount = money_to_cents(
                    request.form.get("paid_amount", "")
                )

            else:

                paid_amount = 0

        except ValueError as error:

            flash(str(error), "error")

            return redirect(url_for("pos"))

        # ----------------------------------
        # Generate invoice number
        # ----------------------------------

        invoice_number = (

            "INV-"

            + datetime.now().strftime("%Y%m%d")

            + "-"

            + uuid4().hex[:12].upper()

        )

        # ----------------------------------
        # Start protected transaction
        # ----------------------------------

        try:

            with closing(get_db_connection()) as conn:

                conn.execute("BEGIN IMMEDIATE")

                with conn:

                    # Check if token was already used.

                    existing_token = conn.execute("""

                        SELECT token

                        FROM checkout_tokens

                        WHERE token = ?

                    """, (
                        checkout_token,
                    )).fetchone()

                    if existing_token:

                        raise ValueError(
                            "This checkout has already been processed."
                        )

                    # Reserve token inside transaction.

                    conn.execute("""

                        INSERT INTO checkout_tokens (
                            token
                        )

                        VALUES (?)

                    """, (
                        checkout_token,
                    ))

                    # Validate customer.

                    if customer_id is not None:

                        customer = conn.execute("""

                            SELECT customer_id

                            FROM customers

                            WHERE customer_id = ?

                        """, (
                            customer_id,
                        )).fetchone()

                        if not customer:

                            raise ValueError(
                                "Selected customer does not exist."
                            )

                    # Recalculate cart from database.

                    items, subtotal = cart_details(conn)

                    if not items:

                        raise ValueError(
                            "Your cart is empty."
                        )

                    if len(items) != len(cart):

                        raise ValueError(
                            "One or more products are unavailable."
                        )

                    # Validate stock and expiry dates.

                    for item in items:

                        if not product_available(item):

                            raise ValueError(
                                f"{item['product_name']} "
                                "is unavailable or expired."
                            )

                        if (
                            item["quantity"] <= 0
                            or item["quantity"]
                            > item["stock_quantity"]
                        ):

                            raise ValueError(
                                f"Insufficient stock for "
                                f"{item['product_name']}."
                            )

                    # Calculate final payment.

                    if discount > subtotal:

                        raise ValueError(
                            "Discount cannot exceed subtotal."
                        )

                    total_amount = subtotal - discount

                    if payment_method == "Card":

                        paid_amount = total_amount

                    if paid_amount < total_amount:

                        raise ValueError(
                            "Insufficient payment amount."
                        )

                    change_amount = (
                        paid_amount - total_amount
                    )

                    # Save sale.

                    cursor = conn.execute("""

                        INSERT INTO sales (

                            invoice_number,
                            customer_id,
                            user_id,
                            subtotal,
                            discount,
                            total_amount,
                            paid_amount,
                            change_amount,
                            payment_method

                        )

                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)

                    """, (

                        invoice_number,

                        customer_id,

                        session["user_id"],

                        subtotal,

                        discount,

                        total_amount,

                        paid_amount,

                        change_amount,

                        payment_method

                    ))

                    sale_id = cursor.lastrowid

                    # Save sale items and deduct stock.

                    for item in items:

                        conn.execute("""

                            INSERT INTO sale_items (

                                sale_id,
                                product_id,
                                quantity,
                                purchase_price,
                                unit_price,
                                total_price

                            )

                            VALUES (?, ?, ?, ?, ?, ?)

                        """, (

                            sale_id,

                            item["product_id"],

                            item["quantity"],

                            item["purchase_price"],

                            item["selling_price"],

                            item["line_total"]

                        ))

                        result = conn.execute("""

                            UPDATE products

                            SET stock_quantity =
                                stock_quantity - ?

                            WHERE product_id = ?

                            AND stock_quantity >= ?

                        """, (

                            item["quantity"],

                            item["product_id"],

                            item["quantity"]

                        ))

                        if result.rowcount != 1:

                            raise ValueError(
                                "Stock changed during checkout. "
                                "Please try again."
                            )

                        # Record inventory movement.

                        conn.execute("""

                            INSERT INTO stock_movements (

                                product_id,
                                movement_type,
                                quantity,
                                reason

                            )

                            VALUES (?, 'OUT', ?, ?)

                        """, (

                            item["product_id"],

                            item["quantity"],

                            f"Sale: {invoice_number}"

                        ))

                # Transaction committed successfully.

            # Clear completed cart and token.

            session.pop("cart", None)

            session.pop("checkout_token", None)

            session.modified = True

            flash(
                "Payment completed successfully.",
                "success"
            )

            return redirect(

                url_for(
                    "receipt",
                    sale_id=sale_id
                )

            )

        except ValueError as error:

            if str(error) == (
                "This checkout has already been processed."
            ):

                session.pop("cart", None)

                session.pop("checkout_token", None)

            flash(str(error), "error")

        except sqlite3.Error:

            app.logger.exception(
                "Checkout transaction failed"
            )

            flash(
                "Checkout failed. "
                "No transaction changes were saved.",
                "error"
            )

        return redirect(url_for("pos"))


    # ======================================
    # SALES RECEIPT
    # ======================================

    @app.route("/receipt/<int:sale_id>")
    @login_required
    def receipt(sale_id):

        with closing(get_db_connection()) as conn:

            sale = conn.execute("""

                SELECT

                    sales.*,

                    users.full_name,

                    customers.customer_name,

                    DATETIME(
                        sales.sale_date,
                        'localtime'
                    ) AS local_date

                FROM sales

                JOIN users
                    ON sales.user_id = users.user_id

                LEFT JOIN customers
                    ON sales.customer_id
                    = customers.customer_id

                WHERE sales.sale_id = ?

            """, (
                sale_id,
            )).fetchone()

            if not sale:

                abort(404)

            if (
                session.get("role") != "admin"
                and sale["user_id"] != session["user_id"]
            ):

                abort(403)

            items = conn.execute("""

                SELECT

                    sale_items.*,

                    products.product_name,

                    products.barcode

                FROM sale_items

                JOIN products
                    ON sale_items.product_id
                    = products.product_id

                WHERE sale_items.sale_id = ?

                ORDER BY sale_items.sale_item_id

            """, (
                sale_id,
            )).fetchall()

        return render_template(

            "receipt.html",

            sale=sale,

            items=items

        )


    # ======================================
    # SALES HISTORY
    # ======================================

    @app.route("/sales")
    @login_required
    def sales_history():

        search = request.args.get(
            "search", ""
        ).strip()

        query = """

            SELECT

                sales.*,

                users.full_name,

                customers.customer_name,

                DATETIME(
                    sales.sale_date,
                    'localtime'
                ) AS local_date

            FROM sales

            JOIN users
                ON sales.user_id = users.user_id

            LEFT JOIN customers
                ON sales.customer_id
                = customers.customer_id

            WHERE 1 = 1

        """

        parameters = []

        if session.get("role") != "admin":

            query += """

                AND sales.user_id = ?

            """

            parameters.append(
                session["user_id"]
            )

        if search:

            query += """

                AND sales.invoice_number LIKE ?

            """

            parameters.append(
                f"%{search}%"
            )

        query += """

            ORDER BY sales.sale_id DESC

        """

        with closing(get_db_connection()) as conn:

            sales = conn.execute(

                query,

                parameters

            ).fetchall()

        total_revenue = sum(

            sale["total_amount"]

            for sale in sales

        )

        return render_template(

            "sales_history.html",

            sales=sales,

            total_revenue=total_revenue,

            search=search

        )
