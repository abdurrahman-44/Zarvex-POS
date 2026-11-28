
from flask import (
    render_template, request, redirect,
    url_for, flash, session, abort
)

from database import get_db_connection
from werkzeug.security import generate_password_hash
from contextlib import closing

import sqlite3
import re


def validate_employee(form):

    full_name = form.get("full_name", "").strip()
    username = form.get("username", "").strip()
    role = form.get("role", "")

    if not full_name or len(full_name) > 150:
        raise ValueError("Enter a valid full name.")

    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,50}", username):
        raise ValueError(
            "Username must contain 3-50 valid characters."
        )

    if role not in ("admin", "cashier"):
        raise ValueError("Invalid employee role.")

    return full_name, username, role


def validate_password(form):

    password = form.get("password", "")
    confirm = form.get("confirm_password", "")

    if len(password) < 8 or len(password) > 128:
        raise ValueError(
            "Password must contain 8-128 characters."
        )

    if password != confirm:
        raise ValueError("Passwords do not match.")

    return password


def register_employee_routes(app, admin_required):

    @app.route("/employees")
    @admin_required
    def employees():

        search = request.args.get("search", "").strip()

        with closing(get_db_connection()) as conn:

            employee_list = conn.execute("""
                SELECT user_id, full_name, username,
                       role, created_at
                FROM users
                WHERE full_name LIKE ?
                   OR username LIKE ?
                ORDER BY full_name
            """, (
                f"%{search}%",
                f"%{search}%"
            )).fetchall()

            stats = conn.execute("""
                SELECT
                    COUNT(*) AS total,
                    COUNT(CASE WHEN role = 'admin'
                        THEN 1 END) AS admins,
                    COUNT(CASE WHEN role = 'cashier'
                        THEN 1 END) AS cashiers
                FROM users
            """).fetchone()

        return render_template(
            "employees.html",
            employees=employee_list,
            stats=stats,
            search=search
        )


    @app.route("/employees/add", methods=["GET", "POST"])
    @admin_required
    def add_employee():

        form = {}

        if request.method == "POST":

            form = request.form.to_dict()

            try:

                name, username, role = validate_employee(form)
                password = validate_password(form)

                password_hash = generate_password_hash(password)

                with closing(get_db_connection()) as conn:

                    with conn:

                        conn.execute("""
                            INSERT INTO users (
                                full_name, username,
                                password, role
                            )
                            VALUES (?, ?, ?, ?)
                        """, (
                            name, username,
                            password_hash, role
                        ))

                flash("Employee registered successfully.", "success")

                return redirect(url_for("employees"))

            except ValueError as error:
                flash(str(error), "error")

            except sqlite3.IntegrityError:
                flash("Username already exists.", "error")

        return render_template(
            "employee_form.html",
            page_title="Add Employee",
            form=form,
            editing=False
        )


    @app.route(
        "/employees/<int:user_id>/edit",
        methods=["GET", "POST"]
    )
    @admin_required
    def edit_employee(user_id):

        with closing(get_db_connection()) as conn:

            employee = conn.execute("""
                SELECT user_id, full_name, username, role
                FROM users
                WHERE user_id = ?
            """, (user_id,)).fetchone()

            if not employee:
                abort(404)

            form = dict(employee)

            if request.method == "POST":

                form = request.form.to_dict()

                try:

                    name, username, role = validate_employee(form)

                    if user_id == session["user_id"] and role != "admin":

                        raise ValueError(
                            "You cannot remove your own administrator role."
                        )

                    with conn:

                        conn.execute("""
                            UPDATE users
                            SET full_name = ?,
                                username = ?,
                                role = ?
                            WHERE user_id = ?
                        """, (
                            name, username, role, user_id
                        ))

                    if user_id == session["user_id"]:

                        session["full_name"] = name
                        session["username"] = username

                    flash("Employee updated successfully.", "success")

                    return redirect(url_for("employees"))

                except ValueError as error:
                    flash(str(error), "error")

                except sqlite3.IntegrityError:
                    flash("Username already exists.", "error")

        return render_template(
            "employee_form.html",
            page_title="Edit Employee",
            form=form,
            editing=True
        )


    @app.route(
        "/employees/<int:user_id>/password",
        methods=["GET", "POST"]
    )
    @admin_required
    def reset_employee_password(user_id):

        with closing(get_db_connection()) as conn:

            employee = conn.execute("""
                SELECT user_id, full_name, username
                FROM users
                WHERE user_id = ?
            """, (user_id,)).fetchone()

            if not employee:
                abort(404)

            if request.method == "POST":

                try:

                    password = validate_password(request.form)

                    with conn:

                        conn.execute("""
                            UPDATE users
                            SET password = ?
                            WHERE user_id = ?
                        """, (
                            generate_password_hash(password),
                            user_id
                        ))

                    if user_id == session["user_id"]:

                        session.clear()

                        flash(
                            "Password changed. Please log in again.",
                            "success"
                        )

                        return redirect(url_for("login"))

                    flash("Password reset successfully.", "success")

                    return redirect(url_for("employees"))

                except ValueError as error:
                    flash(str(error), "error")

        return render_template(
            "employee_password.html",
            employee=employee
        )
