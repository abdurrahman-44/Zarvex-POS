
import unittest
import sqlite3
import tempfile
import shutil
import subprocess
import sys

from pathlib import Path
from contextlib import closing


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DATABASE = BASE_DIR / "pos.db"


# ==========================================
# DATABASE TESTS
# ==========================================

class DatabaseTests(unittest.TestCase):

    def test_database_exists(self):

        self.assertTrue(DATABASE.is_file())


    def test_database_integrity(self):

        with closing(sqlite3.connect(
            DATABASE.as_uri() + "?mode=ro",
            uri=True
        )) as conn:

            result = conn.execute(
                "PRAGMA integrity_check"
            ).fetchall()

            self.assertEqual(result, [("ok",)])


    def test_required_tables(self):

        required_tables = {

            "users",
            "categories",
            "products",
            "customers",
            "suppliers",
            "sales",
            "sale_items",
            "stock_movements",
            "settings",
            "checkout_tokens"

        }

        with closing(sqlite3.connect(
            DATABASE.as_uri() + "?mode=ro",
            uri=True
        )) as conn:

            tables = {

                row[0]

                for row in conn.execute("""

                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table'

                """)

            }

        self.assertTrue(
            required_tables.issubset(tables)
        )


    def test_foreign_keys(self):

        with closing(sqlite3.connect(
            DATABASE.as_uri() + "?mode=ro",
            uri=True
        )) as conn:

            errors = conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()

        self.assertEqual(errors, [])


    def test_no_negative_stock(self):

        with closing(sqlite3.connect(
            DATABASE.as_uri() + "?mode=ro",
            uri=True
        )) as conn:

            count = conn.execute("""

                SELECT COUNT(*)
                FROM products
                WHERE stock_quantity < 0

            """).fetchone()[0]

        self.assertEqual(count, 0)


    def test_admin_exists(self):

        with closing(sqlite3.connect(
            DATABASE.as_uri() + "?mode=ro",
            uri=True
        )) as conn:

            count = conn.execute("""

                SELECT COUNT(*)
                FROM users
                WHERE role = 'admin'

            """).fetchone()[0]

        self.assertGreater(count, 0)


# ==========================================
# PROJECT FILE TESTS
# ==========================================

class ProjectFileTests(unittest.TestCase):

    def test_required_files(self):

        required_files = [

            "app.py",
            "database.py",
            "billing.py",
            "customers.py",
            "suppliers.py",
            "reports.py",
            "employees.py",
            "settings.py",
            "backup_database.py",
            "restore_database.py",
            "templates/base.html",
            "templates/login.html",
            "templates/dashboard.html",
            "templates/pos.html",
            "templates/receipt.html",
            "templates/error.html",
            "static/css/error.css"

        ]

        for filename in required_files:

            with self.subTest(file=filename):

                path = BASE_DIR / filename

                self.assertTrue(
                    path.is_file(),
                    f"Missing file: {filename}"
                )

                self.assertGreater(
                    path.stat().st_size,
                    0,
                    f"Empty file: {filename}"
                )


# ==========================================
# ISOLATED FLASK APPLICATION TESTS
# ==========================================

class ApplicationTests(unittest.TestCase):

    def test_flask_application(self):

        with tempfile.TemporaryDirectory(
            prefix="zarvex_test_"
        ) as folder:

            test_dir = Path(folder)

            modules = [

                "app.py",
                "database.py",
                "billing.py",
                "customers.py",
                "suppliers.py",
                "reports.py",
                "employees.py",
                "settings.py",
                "demo.py"

            ]

            for filename in modules:

                shutil.copy2(
                    BASE_DIR / filename,
                    test_dir / filename
                )

            shutil.copytree(
                BASE_DIR / "templates",
                test_dir / "templates"
            )

            shutil.copytree(
                BASE_DIR / "static",
                test_dir / "static"
            )

            # Create a consistent test database copy.

            with closing(sqlite3.connect(
                DATABASE.as_uri() + "?mode=ro",
                uri=True
            )) as source:

                with closing(sqlite3.connect(
                    test_dir / "pos.db"
                )) as target:

                    source.backup(target)

            # Run tests inside the temporary project.

            test_code = """
import unittest
import hashlib

from flask import abort
from app import app
from database import get_db_connection
from contextlib import closing


# Prevent exceptions from bypassing error handlers.

app.config["TESTING"] = True
app.config["PROPAGATE_EXCEPTIONS"] = False


# Temporary test-only routes.
# These are not added to the real application.

@app.route("/__test_500")
def test_error_500():
    abort(500)


class FlaskTests(unittest.TestCase):

    def setUp(self):

        self.client = app.test_client()


    def login_as(self, role):

        with closing(get_db_connection()) as conn:

            user = conn.execute(
                "SELECT * FROM users WHERE role = ? LIMIT 1",
                (role,)
            ).fetchone()

        if user is None:

            self.skipTest(
                "No account available for role: " + role
            )

        with self.client.session_transaction() as session:

            session["user_id"] = user["user_id"]
            session["full_name"] = user["full_name"]
            session["username"] = user["username"]
            session["role"] = user["role"]

            session["auth_version"] = hashlib.sha256(
                user["password"].encode("utf-8")
            ).hexdigest()

            session["csrf_token"] = "test-csrf-token"


    def test_login_page(self):

        response = self.client.get("/login")

        self.assertEqual(response.status_code, 200)


    def test_home_redirect(self):

        response = self.client.get("/")

        self.assertEqual(response.status_code, 302)


    def test_protected_dashboard(self):

        response = self.client.get("/dashboard")

        self.assertEqual(response.status_code, 302)


    def test_protected_pos(self):

        response = self.client.get("/pos")

        self.assertEqual(response.status_code, 302)


    def test_error_404(self):

        response = self.client.get("/missing-test-page")

        self.assertEqual(response.status_code, 404)

        self.assertIn(b"404", response.data)


    def test_error_400(self):

        response = self.client.post(
            "/login",
            data={}
        )

        self.assertEqual(response.status_code, 400)


    def test_error_500(self):

        response = self.client.get("/__test_500")

        self.assertEqual(response.status_code, 500)

        self.assertIn(b"500", response.data)


    def test_error_stylesheet(self):

        response = self.client.get(
            "/static/css/error.css"
        )

        self.assertEqual(response.status_code, 200)

        response.close()


    def test_admin_pages(self):

        self.login_as("admin")

        pages = [

            "/dashboard",
            "/products",
            "/categories",
            "/inventory",
            "/customers",
            "/suppliers",
            "/reports",
            "/employees",
            "/settings",
            "/pos",
            "/sales"

        ]

        for page in pages:

            with self.subTest(page=page):

                response = self.client.get(page)

                self.assertEqual(
                    response.status_code,
                    200,
                    page
                )


    def test_cashier_pos(self):

        self.login_as("cashier")

        response = self.client.get("/pos")

        self.assertEqual(response.status_code, 200)


    def test_cashier_sales_history(self):

        self.login_as("cashier")

        response = self.client.get("/sales")

        self.assertEqual(response.status_code, 200)


    def test_cashier_restrictions(self):

        self.login_as("cashier")

        restricted_pages = [

            "/dashboard",
            "/products",
            "/categories",
            "/inventory",
            "/customers",
            "/suppliers",
            "/reports",
            "/employees",
            "/settings"

        ]

        for page in restricted_pages:

            with self.subTest(page=page):

                response = self.client.get(page)

                self.assertEqual(
                    response.status_code,
                    403,
                    page
                )


if __name__ == "__main__":

    unittest.main(verbosity=2)

"""

            test_file = test_dir / "flask_tests.py"

            test_file.write_text(
                test_code,
                encoding="utf-8"
            )

            result = subprocess.run(

                [sys.executable, str(test_file)],

                cwd=test_dir,

                capture_output=True,

                text=True,

                timeout=120

            )

            print(result.stdout)

            print(result.stderr)

            self.assertEqual(
                result.returncode,
                0,
                "Flask application tests failed."
            )


# ==========================================
# RUN ALL TESTS
# ==========================================

if __name__ == "__main__":

    print("\n" + "=" * 60)

    print("ZARVEX POS - SYSTEM TESTING")

    print("=" * 60 + "\n")

    unittest.main(verbosity=2)
