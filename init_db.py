"""
StayGenius AI - Database Initialization Script
Executes SQL schema creation and seeds realistic initial records.
Usage:
    python init_db.py            # Initializes MySQL database (reads db_config.py / .env)
    python init_db.py --sqlite   # Initializes local SQLite database
"""

import sys
import os
import db_config
from db_config import MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB, SQLITE_DB_PATH


def init_mysql():
    """Initializes MySQL schema and seed data via PyMySQL (supports local & cloud MySQL)."""
    import pymysql
    print(f"Connecting to MySQL server at {MYSQL_HOST}:{MYSQL_PORT} as {MYSQL_USER} (database: {MYSQL_DB})...")
    try:
        connect_kwargs = {
            "host": MYSQL_HOST,
            "port": MYSQL_PORT,
            "user": MYSQL_USER,
            "password": MYSQL_PASSWORD,
            "charset": "utf8mb4",
            "autocommit": True,
            "connect_timeout": db_config.DB_CONNECT_TIMEOUT,
        }
        connect_kwargs.update(db_config.get_mysql_ssl_kwargs())

        # Try connecting directly to target database first (common for managed cloud MySQL)
        try:
            conn = pymysql.connect(database=MYSQL_DB, **connect_kwargs)
        except Exception:
            conn = pymysql.connect(**connect_kwargs)
            with conn.cursor() as cur:
                try:
                    print(f"Creating database `{MYSQL_DB}` if not exists...")
                    cur.execute(
                        f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DB}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
                    )
                except Exception as db_create_err:
                    print(f"Note: Skipping CREATE DATABASE ({db_create_err}); attempting to use `{MYSQL_DB}`...")
                cur.execute(f"USE `{MYSQL_DB}`;")

        with conn.cursor() as cur:
            schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
            with open(schema_path, "r", encoding="utf-8") as f:
                sql_script = f.read()

            # Execute statements separated by semicolon, stripping leading comment lines
            commands = sql_script.split(";")
            executed = 0
            for cmd in commands:
                lines = [
                    ln for ln in cmd.splitlines()
                    if ln.strip() and not ln.strip().startswith("--")
                ]
                cmd_clean = "\n".join(lines).strip()
                if not cmd_clean:
                    continue
                upper_cmd = cmd_clean.upper()
                # Skip hardcoded database creation/switch so cloud DB names work cleanly
                if upper_cmd.startswith("CREATE DATABASE") or upper_cmd.startswith("USE "):
                    continue
                cur.execute(cmd_clean)
                executed += 1

            print(f"Successfully executed {executed} schema statements in MySQL database `{MYSQL_DB}`.")
        conn.close()

        # Run Phase 2 migrations and seed any remaining operational records (FAQs, housekeeping, etc.)
        import db
        db.ensure_phase2_schema()
        db.seed_initial_data_if_empty()
        print("Phase 2 schema migration and seed verification completed.")
        return True
    except Exception as e:
        print(f"MySQL Initialization Error: {e}")
        return False


def init_sqlite():
    """Initializes local SQLite database with equivalent schema for offline testing."""
    import sqlite3
    print(f"Initializing local SQLite database at: {SQLITE_DB_PATH}")
    try:
        conn = sqlite3.connect(SQLITE_DB_PATH)
        cur = conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS rooms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                number TEXT UNIQUE NOT NULL,
                type TEXT NOT NULL,
                price REAL NOT NULL,
                capacity INTEGER NOT NULL DEFAULT 2,
                floor TEXT NOT NULL DEFAULT 'Floor 1',
                bed_type TEXT NOT NULL DEFAULT 'Double Bed',
                status TEXT NOT NULL DEFAULT 'Available',
                amenities TEXT,
                image TEXT,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                booking_code TEXT UNIQUE NOT NULL,
                guest_id INTEGER,
                guest_name TEXT NOT NULL,
                guest_email TEXT NOT NULL,
                room_id INTEGER,
                room_number TEXT NOT NULL,
                check_in DATE NOT NULL,
                check_out DATE NOT NULL,
                total_amount REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'Confirmed',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                booking_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                payment_method TEXT DEFAULT 'Credit Card',
                payment_status TEXT DEFAULT 'Completed',
                payment_date DATE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        conn.commit()
        conn.close()

        # Delegate full schema & seeding to db.py
        os.environ["USE_SQLITE_FALLBACK"] = "true"
        import db
        db.ensure_phase2_schema()
        db.seed_initial_data_if_empty()
        print("SQLite database successfully initialized with operational records.")
        return True
    except Exception as e:
        print(f"SQLite Initialization Error: {e}")
        return False


if __name__ == "__main__":
    if "--sqlite" in sys.argv:
        ok = init_sqlite()
    else:
        ok = init_mysql()
    sys.exit(0 if ok else 1)
