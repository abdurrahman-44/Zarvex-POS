
import sqlite3
from pathlib import Path


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DATABASE = BASE_DIR / "pos.db"


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_db_connection():

    conn = sqlite3.connect(DATABASE, timeout=15)

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON")

    return conn


# ==========================================
# INITIALIZE DATABASE
# ==========================================

def init_db():

    conn = get_db_connection()

    try:

        conn.executescript("""

            CREATE TABLE IF NOT EXISTS users (

                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,

                role TEXT NOT NULL
                    CHECK(role IN ('admin', 'cashier')),

                created_at DATETIME DEFAULT CURRENT_TIMESTAMP

            );


            CREATE TABLE IF NOT EXISTS categories (

                category_id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_name TEXT UNIQUE NOT NULL

            );


            CREATE TABLE IF NOT EXISTS suppliers (

                supplier_id INTEGER PRIMARY KEY AUTOINCREMENT,
                supplier_name TEXT NOT NULL,
                phone TEXT,
                email TEXT,
                address TEXT

            );


            CREATE TABLE IF NOT EXISTS customers (

                customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                phone TEXT,
                email TEXT,
                address TEXT

            );


            CREATE TABLE IF NOT EXISTS products (

                product_id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT NOT NULL,
                barcode TEXT UNIQUE NOT NULL,

                category_id INTEGER,
                supplier_id INTEGER,

                purchase_price INTEGER NOT NULL
                    CHECK(purchase_price >= 0),

                selling_price INTEGER NOT NULL
                    CHECK(selling_price >= 0),

                stock_quantity INTEGER DEFAULT 0
                    CHECK(stock_quantity >= 0),

                reorder_level INTEGER DEFAULT 10,

                expiry_date DATE,

                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY(category_id)
                    REFERENCES categories(category_id),

                FOREIGN KEY(supplier_id)
                    REFERENCES suppliers(supplier_id)

            );


            CREATE TABLE IF NOT EXISTS sales (

                sale_id INTEGER PRIMARY KEY AUTOINCREMENT,

                invoice_number TEXT UNIQUE NOT NULL,

                customer_id INTEGER,
                user_id INTEGER NOT NULL,

                subtotal INTEGER NOT NULL,
                discount INTEGER DEFAULT 0,
                total_amount INTEGER NOT NULL,
                paid_amount INTEGER NOT NULL,
                change_amount INTEGER DEFAULT 0,

                payment_method TEXT NOT NULL,

                sale_date DATETIME DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY(customer_id)
                    REFERENCES customers(customer_id),

                FOREIGN KEY(user_id)
                    REFERENCES users(user_id)

            );


            CREATE TABLE IF NOT EXISTS sale_items (

                sale_item_id INTEGER PRIMARY KEY AUTOINCREMENT,

                sale_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,

                quantity INTEGER NOT NULL
                    CHECK(quantity > 0),

                purchase_price INTEGER NOT NULL,
                unit_price INTEGER NOT NULL,
                total_price INTEGER NOT NULL,

                FOREIGN KEY(sale_id)
                    REFERENCES sales(sale_id),

                FOREIGN KEY(product_id)
                    REFERENCES products(product_id)

            );


            CREATE TABLE IF NOT EXISTS stock_movements (

                movement_id INTEGER PRIMARY KEY AUTOINCREMENT,

                product_id INTEGER NOT NULL,

                movement_type TEXT NOT NULL
                    CHECK(movement_type IN ('IN', 'OUT')),

                quantity INTEGER NOT NULL
                    CHECK(quantity > 0),

                reason TEXT,

                movement_date DATETIME DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY(product_id)
                    REFERENCES products(product_id)

            );


            CREATE TABLE IF NOT EXISTS settings (

                setting_key TEXT PRIMARY KEY,
                setting_value TEXT NOT NULL

            );


            CREATE TABLE IF NOT EXISTS checkout_tokens (

                token TEXT PRIMARY KEY,

                created_at DATETIME DEFAULT CURRENT_TIMESTAMP

            );


            CREATE INDEX IF NOT EXISTS idx_sales_date
                ON sales(sale_date);

            CREATE INDEX IF NOT EXISTS idx_sales_customer
                ON sales(customer_id);

            CREATE INDEX IF NOT EXISTS idx_sales_user
                ON sales(user_id);

            CREATE INDEX IF NOT EXISTS idx_sale_items_sale
                ON sale_items(sale_id);

            CREATE INDEX IF NOT EXISTS idx_sale_items_product
                ON sale_items(product_id);

            CREATE INDEX IF NOT EXISTS idx_stock_product
                ON stock_movements(product_id);

        """)

        conn.commit()

        print("Database initialized successfully!")

    finally:

        conn.close()


# ==========================================
# DIRECT EXECUTION
# ==========================================

if __name__ == "__main__":

    init_db()
