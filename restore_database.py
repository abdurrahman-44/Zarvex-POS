
import sqlite3
import sys

from pathlib import Path
from datetime import datetime
from contextlib import closing

from backup_database import (
    DATABASE,
    BACKUP_DIR,
    backup_database,
    verify_database,
    get_database_summary,
    display_summary
)


# ==========================================
# SELECT DATABASE BACKUP
# ==========================================

def select_backup():

    if not BACKUP_DIR.exists():
        raise FileNotFoundError(
            "Backup folder does not exist."
        )

    backups = sorted(
        BACKUP_DIR.glob("*.db"),
        key=lambda file: file.stat().st_mtime,
        reverse=True
    )

    if not backups:
        raise FileNotFoundError(
            "No database backups were found."
        )

    print("\n" + "=" * 60)
    print("ZARVEX POS - DATABASE RECOVERY")
    print("=" * 60)

    for index, file in enumerate(backups, start=1):

        size = file.stat().st_size / 1024

        modified = datetime.fromtimestamp(
            file.stat().st_mtime
        ).strftime("%Y-%m-%d %H:%M:%S")

        print(f"\n[{index}] {file.name}")
        print(f"    Size: {size:,.2f} KB")
        print(f"    Modified: {modified}")

    print("\n[0] Cancel")

    while True:

        try:

            choice = int(
                input("\nSelect backup number: ")
            )

            if choice == 0:
                return None

            if 1 <= choice <= len(backups):
                return backups[choice - 1]

        except ValueError:
            pass

        print("Invalid selection. Please try again.")


# ==========================================
# RESTORE DATABASE
# ==========================================

def restore_database(backup_file):

    source_path = Path(backup_file).resolve()

    if not source_path.is_file():
        raise FileNotFoundError(
            "Selected backup file was not found."
        )

    if source_path == DATABASE.resolve():
        raise ValueError(
            "Cannot restore from the active database."
        )

    print("\nValidating selected backup...")

    with closing(sqlite3.connect(
        source_path.as_uri() + "?mode=ro",
        uri=True,
        timeout=15
    )) as source:

        verify_database(source)

        summary = get_database_summary(source)

        print("\nBackup integrity check: PASSED")
        print(f"Selected backup: {source_path.name}")

        display_summary(summary)

        # SAFETY CONFIRMATION

        print("\n" + "=" * 55)
        print("WARNING: DATABASE RESTORATION")
        print("=" * 55)

        print(
            "Existing records will be replaced "
            "with the selected backup."
        )

        print(
            "Transactions created after the backup "
            "will not exist in the restored database."
        )

        print(
            "An emergency backup will be created "
            "before restoration."
        )

        print(
            "\nStop Flask and close all other "
            "database connections before continuing."
        )

        confirm = input(
            "\nType RESTORE to continue: "
        ).strip()

        if confirm != "RESTORE":

            print("\nRestoration cancelled.")

            return False

        # CREATE EMERGENCY BACKUP

        emergency_backup = None

        if DATABASE.exists():

            print("\nCreating emergency backup...")

            emergency_backup = backup_database(
                prefix="emergency_before_restore"
            )

        # RESTORE DATABASE

        print("\nRestoring selected database...")

        with closing(sqlite3.connect(
            DATABASE,
            timeout=15
        )) as target:

            source.backup(target)

            verify_database(target)

            restored_summary = get_database_summary(
                target
            )

        # DISPLAY RESULT

        print("\n" + "=" * 55)
        print("DATABASE RESTORED SUCCESSFULLY")
        print("=" * 55)

        print(f"Restored from: {source_path.name}")
        print("Integrity: PASSED")

        if emergency_backup:

            print(
                f"Emergency backup: "
                f"{emergency_backup.name}"
            )

        display_summary(restored_summary)

        print("\nRestart Zarvex POS using:")
        print("python app.py")

        print(
            "Log out and log in again after restoration."
        )

        return True


# ==========================================
# MAIN PROGRAM
# ==========================================

def main():

    try:

        if len(sys.argv) > 2:

            print(
                'Usage: python restore_database.py '
                '["backup_file.db"]'
            )

            return 1

        if len(sys.argv) == 2:

            backup_file = Path(sys.argv[1])

        else:

            backup_file = select_backup()

        if backup_file is None:

            print("\nRecovery cancelled.")

            return 0

        restore_database(backup_file)

        return 0

    except (sqlite3.Error, OSError, ValueError) as error:

        print(f"\nRecovery failed: {error}")

        print(
            "Check the database before restarting "
            "the application."
        )

        print(
            "Check the backups folder for a verified "
            "emergency backup."
        )

        return 1

    except (KeyboardInterrupt, EOFError):

        print("\nOperation interrupted.")

        return 1


if __name__ == "__main__":

    raise SystemExit(main())
