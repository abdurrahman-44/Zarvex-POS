
from flask import (
    render_template, request, redirect,
    url_for, flash
)

from database import get_db_connection
from contextlib import closing


DEFAULT_SETTINGS = {
    "store_name": "Zarvex Supermarket",
    "store_address": "",
    "store_phone": "",
    "store_email": "",
    "receipt_footer": "Thank you for shopping with us!"
}


def init_settings():

    with closing(get_db_connection()) as conn:

        with conn:

            conn.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    setting_key TEXT PRIMARY KEY,
                    setting_value TEXT NOT NULL
                )
            """)

            for key, value in DEFAULT_SETTINGS.items():

                conn.execute("""
                    INSERT OR IGNORE INTO settings (
                        setting_key, setting_value
                    )
                    VALUES (?, ?)
                """, (key, value))


def get_settings():

    settings = dict(DEFAULT_SETTINGS)

    with closing(get_db_connection()) as conn:

        rows = conn.execute("""
            SELECT setting_key, setting_value
            FROM settings
        """).fetchall()

        for row in rows:

            settings[row["setting_key"]] = row["setting_value"]

    return settings


def register_settings_routes(app, admin_required):

    init_settings()

    @app.context_processor
    def inject_store_settings():

        return {
            "store_settings": get_settings()
        }

    @app.route("/settings", methods=["GET", "POST"])
    @admin_required
    def settings():

        values = get_settings()

        if request.method == "POST":

            values = {
                key: request.form.get(key, "").strip()
                for key in DEFAULT_SETTINGS
            }

            limits = {
                "store_name": 150,
                "store_address": 300,
                "store_phone": 30,
                "store_email": 150,
                "receipt_footer": 250
            }

            if not values["store_name"]:

                flash("Supermarket name is required.", "error")

            elif any(
                len(values[key]) > limit
                for key, limit in limits.items()
            ):

                flash("One or more values are too long.", "error")

            else:

                with closing(get_db_connection()) as conn:

                    with conn:

                        for key, value in values.items():

                            conn.execute("""
                                INSERT INTO settings (
                                    setting_key, setting_value
                                )
                                VALUES (?, ?)

                                ON CONFLICT(setting_key)
                                DO UPDATE SET
                                    setting_value = excluded.setting_value

                            """, (key, value))

                flash("Settings saved successfully.", "success")

                return redirect(url_for("settings"))

        return render_template(
            "settings.html",
            settings=values
        )
