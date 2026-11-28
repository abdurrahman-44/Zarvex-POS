
from flask import (
    render_template, request, redirect,
    url_for, flash, abort
)

from database import get_db_connection
from customers import validate_contact
from contextlib import closing

import sqlite3


def register_supplier_routes(app, admin_required):

    # ======================================
    # SUPPLIER LIST
    # ======================================

    @app.route("/suppliers")
    @admin_required
    def suppliers():

        search = request.args.get(
            "search", ""
        ).strip()

        query = """
            SELECT suppliers.*,

                   COUNT(products.product_id)
                       AS product_count,

                   COALESCE(
                       SUM(products.stock_quantity), 0
                   ) AS stock_units

            FROM suppliers

            LEFT JOIN products
                ON suppliers.supplier_id =
                   products.supplier_id

            WHERE 1 = 1
        """

        parameters = []

        if search:

            query += """
                AND (
                    supplier_name LIKE ?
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
            GROUP BY suppliers.supplier_id
            ORDER BY supplier_name
        """

        with closing(get_db_connection()) as conn:

            supplier_list = conn.execute(
                query, parameters
            ).fetchall()

            total_suppliers = conn.execute("""
                SELECT COUNT(*) FROM suppliers
            """).fetchone()[0]

            linked_products = conn.execute("""
                SELECT COUNT(*) FROM products
                WHERE supplier_id IS NOT NULL
            """).fetchone()[0]

            unlinked_products = conn.execute("""
                SELECT COUNT(*) FROM products
                WHERE supplier_id IS NULL
            """).fetchone()[0]

        return render_template(
            "suppliers.html",
            suppliers=supplier_list,
            total_suppliers=total_suppliers,
            linked_products=linked_products,
            unlinked_products=unlinked_products,
            search=search
        )


    # ======================================
    # ADD SUPPLIER
    # ======================================

    @app.route(
        "/suppliers/add",
        methods=["GET", "POST"]
    )
    @admin_required
    def add_supplier():

        form_data = {}

        if request.method == "POST":

            form_data = request.form.to_dict()

            try:

                values = validate_contact(request.form)

                with closing(get_db_connection()) as conn:

                    with conn:

                        conn.execute("""
                            INSERT INTO suppliers (
                                supplier_name,
                                phone,
                                email,
                                address
                            )
                            VALUES (?, ?, ?, ?)
                        """, values)

                flash(
                    "Supplier registered successfully.",
                    "success"
                )

                return redirect(url_for("suppliers"))

            except ValueError as error:

                flash(str(error), "error")

            except sqlite3.Error:

                flash("Unable to save supplier.", "error")

        return render_template(
            "contact_form.html",
            contact_type="Supplier",
            page_title="Add Supplier",
            back_endpoint="suppliers",
            form=form_data
        )


    # ======================================
    # EDIT SUPPLIER
    # ======================================

    @app.route(
        "/suppliers/<int:supplier_id>/edit",
        methods=["GET", "POST"]
    )
    @admin_required
    def edit_supplier(supplier_id):

        with closing(get_db_connection()) as conn:

            supplier = conn.execute("""
                SELECT * FROM suppliers
                WHERE supplier_id = ?
            """, (supplier_id,)).fetchone()

            if not supplier:
                abort(404)

            form_data = dict(supplier)

            form_data["name"] = supplier["supplier_name"]

            if request.method == "POST":

                form_data = request.form.to_dict()

                try:

                    values = validate_contact(request.form)

                    with conn:

                        result = conn.execute("""
                            UPDATE suppliers

                            SET supplier_name = ?,
                                phone = ?,
                                email = ?,
                                address = ?

                            WHERE supplier_id = ?
                        """, values + (supplier_id,))

                        if result.rowcount != 1:
                            abort(404)

                    flash(
                        "Supplier updated successfully.",
                        "success"
                    )

                    return redirect(url_for("suppliers"))

                except ValueError as error:

                    flash(str(error), "error")

                except sqlite3.Error:

                    flash(
                        "Unable to update supplier.",
                        "error"
                    )

        return render_template(
            "contact_form.html",
            contact_type="Supplier",
            page_title="Edit Supplier",
            back_endpoint="suppliers",
            form=form_data
        )


    # ======================================
    # SUPPLIER DETAILS
    # ======================================

    @app.route("/suppliers/<int:supplier_id>")
    @admin_required
    def supplier_details(supplier_id):

        with closing(get_db_connection()) as conn:

            supplier = conn.execute("""
                SELECT * FROM suppliers
                WHERE supplier_id = ?
            """, (supplier_id,)).fetchone()

            if not supplier:
                abort(404)

            products = conn.execute("""
                SELECT products.*,
                       categories.category_name

                FROM products

                LEFT JOIN categories
                    ON products.category_id =
                       categories.category_id

                WHERE supplier_id = ?

                ORDER BY product_name
            """, (supplier_id,)).fetchall()

        total_units = sum(
            product["stock_quantity"]
            for product in products
        )

        stock_value = sum(
            product["stock_quantity"] *
            product["purchase_price"]
            for product in products
        )

        return render_template(
            "supplier_details.html",
            supplier=supplier,
            products=products,
            total_units=total_units,
            stock_value=stock_value
        )


    # ======================================
    # DELETE SUPPLIER
    # ======================================

    @app.route(
        "/suppliers/<int:supplier_id>/delete",
        methods=["POST"]
    )
    @admin_required
    def delete_supplier(supplier_id):

        if request.form.get("confirm_delete") != "yes":

            flash("Please confirm deletion.", "error")

            return redirect(url_for("suppliers"))

        with closing(get_db_connection()) as conn:

            try:

                with conn:

                    result = conn.execute("""
                        DELETE FROM suppliers

                        WHERE supplier_id = ?

                        AND NOT EXISTS (
                            SELECT 1 FROM products

                            WHERE products.supplier_id =
                                  suppliers.supplier_id
                        )
                    """, (supplier_id,))

                if result.rowcount:

                    flash(
                        "Supplier deleted successfully.",
                        "success"
                    )

                else:

                    flash(
                        "Cannot delete a supplier linked "
                        "to products, or supplier "
                        "does not exist.",
                        "error"
                    )

            except sqlite3.IntegrityError:

                flash(
                    "Supplier is currently in use.",
                    "error"
                )

        return redirect(url_for("suppliers"))


    # ======================================
    # ASSIGN SUPPLIER TO PRODUCT
    # ======================================

    @app.route(
        "/products/<int:product_id>/supplier",
        methods=["POST"]
    )
    @admin_required
    def assign_supplier(product_id):

        selected = request.form.get(
            "supplier_id", ""
        ).strip()

        try:

            supplier_id = int(selected) if selected else None

            with closing(get_db_connection()) as conn:

                with conn:

                    if supplier_id is not None:

                        supplier = conn.execute("""
                            SELECT supplier_id
                            FROM suppliers
                            WHERE supplier_id = ?
                        """, (supplier_id,)).fetchone()

                        if not supplier:
                            raise ValueError("Invalid supplier.")

                    result = conn.execute("""
                        UPDATE products
                        SET supplier_id = ?
                        WHERE product_id = ?
                    """, (supplier_id, product_id))

                    if result.rowcount != 1:
                        abort(404)

            flash(
                "Product supplier updated successfully.",
                "success"
            )

        except ValueError as error:

            flash(str(error), "error")

        except sqlite3.Error:

            flash(
                "Unable to assign supplier.",
                "error"
            )

        return redirect(url_for("products"))


    # ======================================
    # PRODUCT SUPPLIER MANAGEMENT PAGE
    # ======================================

    @app.route("/suppliers/assign")
    @admin_required
    def supplier_assignments():

        with closing(get_db_connection()) as conn:

            products = conn.execute("""
                SELECT products.*,
                       suppliers.supplier_name

                FROM products

                LEFT JOIN suppliers
                    ON products.supplier_id =
                       suppliers.supplier_id

                ORDER BY product_name
            """).fetchall()

            suppliers = conn.execute("""
                SELECT * FROM suppliers
                ORDER BY supplier_name
            """).fetchall()

        return render_template(
            "supplier_assignments.html",
            products=products,
            suppliers=suppliers
        )
