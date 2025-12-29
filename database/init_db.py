"""
Initialize the database for Factory Attendance System
"""
import sqlite3
import os
import sys
from datetime import datetime


def init_database(db_path="attendance.db"):
    """Initialize database with schema"""

    script_dir = os.path.dirname(os.path.abspath(__file__))
    schema_path = os.path.join(script_dir, "schema.sql")

    db_dir = os.path.dirname(db_path)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    if os.path.exists(db_path):
        print(f"Database already exists at {db_path}")
        backup = input("Backup existing database? (y/n): ").strip().lower()
        if backup == "y":
            backup_path = f"{db_path}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            os.rename(db_path, backup_path)
            print(f"Database backed up to: {backup_path}")
        else:
            print("Using existing database")
            return db_path

    print(f"Initializing new database at {db_path}")

    if not os.path.exists(schema_path):
        raise FileNotFoundError(f"Schema file not found: {schema_path}")

    with open(schema_path, "r", encoding="utf-8") as f:
        schema = f.read()

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.executescript(schema)

    cursor.executemany(
        """
        INSERT OR IGNORE INTO operators
        (badge_id, employee_id, full_name, department, shift_pattern)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            (101, "EMP001", "John Smith", "Assembly", "Morning"),
            (102, "EMP002", "Sarah Johnson", "Quality Control", "Evening"),
            (103, "EMP003", "Mike Wilson", "Packaging", "Night"),
            (104, "EMP004", "Emma Brown", "Assembly", "Morning"),
            (105, "EMP005", "David Lee", "Maintenance", "Evening"),
        ],
    )

    conn.commit()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()

    print("\nCreated tables:")
    for table in tables:
        print(f"  - {table[0]}")

    cursor.execute("SELECT COUNT(*) FROM operators")
    operator_count = cursor.fetchone()[0]
    print(f"\nAdded {operator_count} sample operators")

    conn.close()

    print(f"\nDatabase initialized successfully at {db_path}")
    return db_path


if __name__ == "__main__":
    default_db = "attendance.db"

    db_path = sys.argv[1] if len(sys.argv) > 1 else default_db

    init_database(db_path)
