
from flask import (
    render_template, request, redirect,
    url_for, flash, abort
)

from database import get_db_connection
from contextlib import closing

import sqlite3


def validate_contact(form):

    name = form.get("name", "").strip()
    phone = form.get("phone", "").strip()
    email = form.get("email", "").strip()
    address = form.get("address", "").strip()

    if not name or len(name) > 150:
        raise ValueError("Enter a valid name.")

    if len(phone) > 30:
        raise ValueError("Phone number is too long.")

    if len(email) > 150:
        raise ValueError("Email address is too long.")

    if email and (
        "@" not in email or
        not email.split("@")[0] or
        not email.split("@")[-1]
    ):
        raise ValueError("Enter a valid email address.")

    if len(address) > 500:
        raise ValueError("Address is too long.")

    return name, phone, email, address


def register_customer_routes(app, admin_required):

    # ======================================
    # CUSTOMER LIST
    # ======================================

    @app.route("/customers")
    @admin_required
    def customers():

        search = request.args.get(
            "search", ""
        ).strip()

        query = """
            SELECT customers.*,
                   COUNT(sales.sale_id) AS purchase_count,
                   COALESCE(
                       SUM(sales.total_amount), 0
                   ) AS total_spent

            FROM customers

            LEFT JOIN sales
                ON customers.customer_id =
                   sales.customer_id

            WHERE 1 = 1
        """

        parameters = []

        if search:

            query += """
                AND (
                    customer_name LIKE ?
                    OR phone LIKE ?
                    OR email LIKE ?
                )
            """

            parameters.extend([
                f"%{search}%",
                f"%{search}%",
                f"%{search}%"
            ])

        query += """
            GROUP BY customers.customer_id
            ORDER BY customer_name
        """

        with closing(get_db_connection()) as conn:

            customer_list = conn.execute(
                query, parameters
            ).fetchall()

            total_customers = conn.execute("""
                SELECT COUNT(*) FROM customers
            """).fetchone()[0]

            statistics = conn.execute("""
                SELECT COUNT(*) AS total_purchases,
                       COALESCE(
                           SUM(total_amount), 0
                       ) AS total_spending

                FROM sales
                WHERE customer_id IS NOT NULL
            """).fetchone()

        return render_template(
            "customers.html",
            customers=customer_list,
            total_customers=total_customers,
            stats=statistics,
            search=search
        )


    # ======================================
    # ADD CUSTOMER
    # ======================================

    @app.route(
        "/customers/add",
        methods=["GET", "POST"]
    )
    @admin_required
    def add_customer():

        form_data = {}

        if request.method == "POST":

            form_data = request.form.to_dict()

            try:

                values = validate_contact(request.form)

                with closing(get_db_connection()) as conn:

                    with conn:

                        conn.execute("""
                            INSERT INTO customers (
                                customer_name,
                                phone,
                                email,
                                address
                            )
                            VALUES (?, ?, ?, ?)
                        """, values)

                flash(
                    "Customer registered successfully.",
                    "success"
                )

                return redirect(url_for("customers"))

            except ValueError as error:

                flash(str(error), "error")

            except sqlite3.Error:

                app.logger.exception(
                    "Customer registration failed"
                )

                flash("Unable to save customer.", "error")

        return render_template(
            "contact_form.html",
            contact_type="Customer",
            page_title="Add Customer",
            back_endpoint="customers",
            form=form_data
        )


    # ======================================
    # EDIT CUSTOMER
    # ======================================

    @app.route(
        "/customers/<int:customer_id>/edit",
        methods=["GET", "POST"]
    )
    @admin_required
    def edit_customer(customer_id):

        with closing(get_db_connection()) as conn:

            customer = conn.execute("""
                SELECT * FROM customers
                WHERE customer_id = ?
            """, (customer_id,)).fetchone()

            if not customer:
                abort(404)

            form_data = dict(customer)

            form_data["name"] = customer["customer_name"]

            if request.method == "POST":

                form_data = request.form.to_dict()

                try:

                    values = validate_contact(request.form)

                    with conn:

                        result = conn.execute("""
                            UPDATE customers

                            SET customer_name = ?,
                                phone = ?,
                                email = ?,
                                address = ?

                            WHERE customer_id = ?
                        """, values + (customer_id,))

                        if result.rowcount != 1:
                            abort(404)

                    flash(
                        "Customer updated successfully.",
                        "success"
                    )

                    return redirect(url_for("customers"))

                except ValueError as error:

                    flash(str(error), "error")

                except sqlite3.Error:

                    flash(
                        "Unable to update customer.",
                        "error"
                    )

        return render_template(
            "contact_form.html",
            contact_type="Customer",
            page_title="Edit Customer",
            back_endpoint="customers",
            form=form_data
        )


    # ======================================
    # CUSTOMER DETAILS AND PURCHASE HISTORY
    # ======================================

    @app.route("/customers/<int:customer_id>")
    @admin_required
    def customer_details(customer_id):

        with closing(get_db_connection()) as conn:

            customer = conn.execute("""
                SELECT * FROM customers
                WHERE customer_id = ?
            """, (customer_id,)).fetchone()

            if not customer:
                abort(404)

            purchases = conn.execute("""
                SELECT sales.*,
                       DATETIME(
                           sale_date, 'localtime'
                       ) AS local_date

                FROM sales

                WHERE customer_id = ?

                ORDER BY sale_id DESC
            """, (customer_id,)).fetchall()

        total_spent = sum(
            sale["total_amount"]
            for sale in purchases
        )

        return render_template(
            "customer_details.html",
            customer=customer,
            purchases=purchases,
            total_spent=total_spent
        )


    # ======================================
    # DELETE CUSTOMER
    # ======================================

    @app.route(
        "/customers/<int:customer_id>/delete",
        methods=["POST"]
    )
    @admin_required
    def delete_customer(customer_id):

        if request.form.get("confirm_delete") != "yes":

            flash("Please confirm deletion.", "error")

            return redirect(url_for("customers"))

        with closing(get_db_connection()) as conn:

            try:

                with conn:

                    result = conn.execute("""
                        DELETE FROM customers

                        WHERE customer_id = ?

                        AND NOT EXISTS (
                            SELECT 1 FROM sales

                            WHERE sales.customer_id =
                                  customers.customer_id
                        )
                    """, (customer_id,))

                if result.rowcount:

                    flash(
                        "Customer deleted successfully.",
                        "success"
                    )

                else:

                    flash(
                        "Cannot delete a customer with "
                        "purchase history, or customer "
                        "does not exist.",
                        "error"
                    )

            except sqlite3.IntegrityError:

                flash(
                    "Customer is currently in use.",
                    "error"
                )

        return redirect(url_for("customers"))
