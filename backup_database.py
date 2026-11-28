
import sqlite3
from pathlib import Path
from datetime import datetime
from contextlib import closing


# DATABASE CONFIGURATION

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "pos.db"
BACKUP_DIR = BASE_DIR / "backups"


REQUIRED_TABLES = {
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


# VERIFY DATABASE

def verify_database(conn):

    integrity = conn.execute(
        "PRAGMA integrity_check"
    ).fetchall()

    if any(row[0] != "ok" for row in integrity):
        raise ValueError("Database integrity check failed.")

    tables = {
        row[0]
        for row in conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
        """)
    }

    missing = REQUIRED_TABLES - tables

    if missing:
        raise ValueError(
            "Missing database tables: "
            + ", ".join(sorted(missing))
        )

    foreign_key_errors = conn.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    if foreign_key_errors:
        raise ValueError(
            "Database contains invalid relationships."
        )

    return True


# DATABASE RECORD SUMMARY

def get_database_summary(conn):

    summary = {}

    for table in sorted(REQUIRED_TABLES):

        count = conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        summary[table] = count

    return summary


# DISPLAY SUMMARY

def display_summary(summary):

    print("\nDATABASE RECORD SUMMARY")
    print("-" * 45)

    for table, count in summary.items():

        label = table.replace("_", " ").title()

        print(f"{label:<25} {count:>10,}")

    print("-" * 45)


# CREATE DATABASE BACKUP

def backup_database(prefix="zarvex_backup"):

    if not DATABASE.is_file():
        raise FileNotFoundError(
            "Zarvex database was not found."
        )

    BACKUP_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    destination = BACKUP_DIR / (
        f"{prefix}_{timestamp}.db"
    )

    temporary = destination.with_suffix(".tmp")

    print("\nCreating database backup...")

    try:

        with closing(sqlite3.connect(
            DATABASE.as_uri() + "?mode=ro",
            uri=True,
            timeout=15
        )) as source:

            with closing(sqlite3.connect(
                temporary,
                timeout=15
            )) as target:

                source.backup(target)

                verify_database(target)

                summary = get_database_summary(target)

        temporary.replace(destination)

    except Exception:

        temporary.unlink(missing_ok=True)

        raise

    size_kb = destination.stat().st_size / 1024

    print("\n" + "=" * 50)
    print("DATABASE BACKUP SUCCESSFUL")
    print("=" * 50)

    print(f"Backup name : {destination.name}")
    print(f"File size   : {size_kb:,.2f} KB")
    print("Integrity   : PASSED")
    print(f"Location    : {destination}")

    display_summary(summary)

    return destination


# RUN BACKUP

if __name__ == "__main__":

    try:

        backup_database()

    except (sqlite3.Error, OSError, ValueError) as error:

        print(f"\nBackup failed: {error}")

        raise SystemExit(1)
