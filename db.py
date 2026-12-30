"""
StayGenius AI - Database Manager & Query Engine (Phase 1 & Phase 2 MySQL Integration)
Executes real SQL queries against MySQL database, manages Phase 2 dynamic pricing schema
(base_price, current_price, demand_score), calculates dashboard statistics,
and provides connection health checks and full CRUD persistence.
"""

import os
import time
import secrets
import hashlib
import pymysql
import pymysql.cursors
from datetime import datetime, date, timedelta
import db_config

from db_config import (
    MYSQL_HOST,
    MYSQL_PORT,
    MYSQL_USER,
    MYSQL_PASSWORD,
    MYSQL_DB,
    MYSQL_CONNECT_TIMEOUT,
    USE_SQLITE_FALLBACK,
    SQLITE_DB_PATH
)

# Global tracker for last successful synchronization
_last_sync_timestamp = None


def _is_sqlite_conn(conn):
    """Accurately detects whether the active connection object is SQLite."""
    return conn.__class__.__module__.startswith("sqlite3")


def _can_reach_mysql():
    """Quick socket check to verify MySQL port reachability."""
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.8)
        result = s.connect_ex((MYSQL_HOST, MYSQL_PORT))
        s.close()
        return result == 0
    except Exception:
        return False


def get_db_connection():
    """
    Establishes and returns a live connection to the database.
    Attempts real MySQL connection via PyMySQL.
    Falls back to SQLite only if USE_SQLITE_FALLBACK is explicitly enabled.
    """
    if USE_SQLITE_FALLBACK and not _can_reach_mysql():
        import sqlite3
        conn = sqlite3.connect(SQLITE_DB_PATH, timeout=30.0)
        conn.row_factory = sqlite3.Row
        return conn

    # Production Real MySQL Connection
    connect_kwargs = {
        "host": MYSQL_HOST,
        "port": MYSQL_PORT,
        "user": MYSQL_USER,
        "password": MYSQL_PASSWORD,
        "database": MYSQL_DB,
        "charset": "utf8mb4",
        "cursorclass": pymysql.cursors.DictCursor,
        "connect_timeout": MYSQL_CONNECT_TIMEOUT,
        "autocommit": True,
    }
    connect_kwargs.update(db_config.get_mysql_ssl_kwargs())
    connection = pymysql.connect(**connect_kwargs)
    return connection


def check_connection():
    """
    Tests database connection status.
    Returns (is_connected: bool, details: dict, error_message: str or None)
    """
    global _last_sync_timestamp
    start_time = time.time()

    if USE_SQLITE_FALLBACK and not _can_reach_mysql():
        try:
            import sqlite3
            conn = sqlite3.connect(SQLITE_DB_PATH, timeout=30.0)
            cur = conn.cursor()
            cur.execute("SELECT 1;")
            cur.fetchone()
            conn.close()
            latency = round((time.time() - start_time) * 1000, 2)
            _last_sync_timestamp = datetime.now()
            return True, {
                "engine": "SQLite (Fallback)",
                "database": "staygenius_hotel.db",
                "latency_ms": latency,
                "last_sync": _last_sync_timestamp.strftime("%d %b %Y, %I:%M:%S %p")
            }, None
        except Exception as e:
            return False, {
                "engine": "SQLite",
                "database": "staygenius_hotel.db",
                "last_sync": _last_sync_timestamp.strftime("%d %b %Y, %I:%M:%S %p") if _last_sync_timestamp else "Never"
            }, str(e)

    # Test Real MySQL Connection
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT 1 AS ping;")
            cur.fetchone()
        conn.close()
        latency = round((time.time() - start_time) * 1000, 2)
        _last_sync_timestamp = datetime.now()
        return True, {
            "engine": "MySQL",
            "host": MYSQL_HOST,
            "port": MYSQL_PORT,
            "database": MYSQL_DB,
            "user": MYSQL_USER,
            "latency_ms": latency,
            "last_sync": _last_sync_timestamp.strftime("%d %b %Y, %I:%M:%S %p")
        }, None
    except Exception as err:
        return False, {
            "engine": "MySQL",
            "host": MYSQL_HOST,
            "port": MYSQL_PORT,
            "database": MYSQL_DB,
            "user": MYSQL_USER,
            "last_sync": _last_sync_timestamp.strftime("%d %b %Y, %I:%M:%S %p") if _last_sync_timestamp else "Never"
        }, f"Could not connect to MySQL server on {MYSQL_HOST}:{MYSQL_PORT}. {str(err)}"


def get_last_sync_time_str():
    """Returns human-readable last sync timestamp."""
    global _last_sync_timestamp
    if _last_sync_timestamp:
        return _last_sync_timestamp.strftime("%d %b %Y, %I:%M:%S %p")
    return "Never"


# -----------------------------------------------------------------------------
# PHASE 2 SCHEMA MIGRATION & IDEMPOTENT OPERATIONAL SEEDING
# -----------------------------------------------------------------------------

def _get_table_columns(cursor, table_name, is_sqlite):
    if is_sqlite:
        cursor.execute(f"PRAGMA table_info({table_name});")
        return {row[1] for row in cursor.fetchall()}
    cursor.execute(f"DESCRIBE {table_name};")
    return {row["Field"] for row in cursor.fetchall()}


def ensure_phase2_schema():
    """
    Ensures core tables (if starting on an empty DB) and Phase 2 dynamic pricing columns
    (base_price, current_price, demand_score) and operational tables exist cleanly.
    Returns (success: bool, actions: list, error: str or None)
    """
    actions = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)

        # 0. Ensure core tables exist cleanly (safe no-op if already initialized via schema.sql)
        if is_sqlite:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS rooms (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    number TEXT UNIQUE NOT NULL,
                    type TEXT NOT NULL,
                    price REAL NOT NULL,
                    base_price REAL NOT NULL DEFAULT 2500.0,
                    current_price REAL NOT NULL DEFAULT 2500.0,
                    demand_score REAL NOT NULL DEFAULT 1.0,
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
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS bookings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    booking_code TEXT UNIQUE NOT NULL,
                    guest_id INTEGER,
                    guest_name TEXT NOT NULL,
                    guest_email TEXT NOT NULL,
                    room_id INTEGER,
                    room_number TEXT,
                    preferred_room_type TEXT,
                    special_requests TEXT,
                    check_in DATE NOT NULL,
                    check_out DATE NOT NULL,
                    total_amount REAL NOT NULL DEFAULT 0.0,
                    status TEXT NOT NULL DEFAULT 'Confirmed',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS payments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    booking_id INTEGER,
                    amount REAL NOT NULL,
                    payment_method TEXT DEFAULT 'Front Desk',
                    payment_status TEXT DEFAULT 'Completed',
                    payment_date DATE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    role TEXT DEFAULT 'General Manager',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
        else:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS rooms (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    number VARCHAR(20) NOT NULL UNIQUE,
                    type VARCHAR(50) NOT NULL,
                    price DECIMAL(10, 2) NOT NULL,
                    base_price DECIMAL(10, 2) NOT NULL DEFAULT 2500.00,
                    current_price DECIMAL(10, 2) NOT NULL DEFAULT 2500.00,
                    demand_score FLOAT NOT NULL DEFAULT 1.0,
                    capacity INT NOT NULL DEFAULT 2,
                    floor VARCHAR(20) NOT NULL DEFAULT 'Floor 1',
                    bed_type VARCHAR(50) NOT NULL DEFAULT 'Double Bed',
                    status ENUM('Available', 'Occupied', 'Reserved', 'Maintenance') NOT NULL DEFAULT 'Available',
                    amenities TEXT,
                    image VARCHAR(255),
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    INDEX idx_room_status (status),
                    INDEX idx_room_type (type),
                    INDEX idx_room_floor (floor)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS bookings (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    booking_code VARCHAR(50) NOT NULL UNIQUE,
                    guest_id INT NULL,
                    guest_name VARCHAR(100) NOT NULL,
                    guest_email VARCHAR(100) NOT NULL,
                    room_id INT NULL,
                    room_number VARCHAR(20) NULL,
                    preferred_room_type VARCHAR(50) NULL,
                    special_requests TEXT NULL,
                    check_in DATE NOT NULL,
                    check_out DATE NOT NULL,
                    total_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
                    status ENUM('Confirmed', 'Checked-In', 'Checked-Out', 'Reserved', 'Cancelled', 'Pending') NOT NULL DEFAULT 'Confirmed',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_booking_dates (check_in, check_out),
                    INDEX idx_booking_status (status),
                    INDEX idx_booking_room (room_number)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS payments (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    booking_id INT NULL,
                    amount DECIMAL(10, 2) NOT NULL,
                    payment_method VARCHAR(50) DEFAULT 'Front Desk',
                    payment_status VARCHAR(50) DEFAULT 'Pending',
                    payment_date DATE NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_payment_status (payment_status),
                    INDEX idx_payment_date (payment_date)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    email VARCHAR(100) NOT NULL UNIQUE,
                    password_hash VARCHAR(255) NOT NULL,
                    role VARCHAR(50) DEFAULT 'General Manager',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

        # 1. Ensure rooms table has Phase 2 dynamic pricing columns
        room_cols = _get_table_columns(cursor, "rooms", is_sqlite)
        if "base_price" not in room_cols:
            cursor.execute("ALTER TABLE rooms ADD COLUMN base_price DECIMAL(10, 2) NOT NULL DEFAULT 2500.00;")
            actions.append("Added rooms.base_price")
        if "current_price" not in room_cols:
            cursor.execute("ALTER TABLE rooms ADD COLUMN current_price DECIMAL(10, 2) NOT NULL DEFAULT 2500.00;")
            actions.append("Added rooms.current_price")
        if "demand_score" not in room_cols:
            cursor.execute("ALTER TABLE rooms ADD COLUMN demand_score FLOAT NOT NULL DEFAULT 1.0;")
            actions.append("Added rooms.demand_score")

        # Backfill base_price and current_price from existing price column if needed
        cursor.execute("""
            UPDATE rooms
            SET base_price = CASE WHEN base_price IS NULL OR base_price <= 0 THEN price ELSE base_price END,
                current_price = CASE WHEN current_price IS NULL OR current_price <= 0 THEN price ELSE current_price END,
                demand_score = CASE WHEN demand_score IS NULL OR demand_score <= 0 THEN 1.0 ELSE demand_score END;
        """)

        # 2. Ensure bookings table has preferred_room_type and special_requests
        booking_cols = _get_table_columns(cursor, "bookings", is_sqlite)
        if "preferred_room_type" not in booking_cols:
            cursor.execute("ALTER TABLE bookings ADD COLUMN preferred_room_type VARCHAR(50) NULL;")
            actions.append("Added bookings.preferred_room_type")
        if "special_requests" not in booking_cols:
            cursor.execute("ALTER TABLE bookings ADD COLUMN special_requests TEXT NULL;")
            actions.append("Added bookings.special_requests")

        if not is_sqlite:
            # Allow NULL room_number for Pending guest requests
            try:
                cursor.execute("ALTER TABLE bookings MODIFY COLUMN room_number VARCHAR(20) NULL;")
            except Exception:
                pass

        # 4. Ensure guests table exists for Guest Directory module
        if is_sqlite:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS guests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name VARCHAR(100) NOT NULL,
                    email VARCHAR(100) NOT NULL UNIQUE,
                    phone VARCHAR(30),
                    id_proof VARCHAR(50),
                    vip_tier VARCHAR(30) DEFAULT 'Standard',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
        else:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS guests (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    email VARCHAR(100) NOT NULL UNIQUE,
                    phone VARCHAR(30),
                    id_proof VARCHAR(50),
                    vip_tier VARCHAR(30) DEFAULT 'Standard',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_guest_email (email)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
            guest_cols = _get_table_columns(cursor, "guests", is_sqlite)
            if "vip_tier" not in guest_cols:
                cursor.execute("ALTER TABLE guests ADD COLUMN vip_tier VARCHAR(30) DEFAULT 'Standard';")
                actions.append("Added guests.vip_tier")

        # 5. Ensure AI Chatbot tables (`faq_knowledge_base` & `chatbot_logs`) exist
        if is_sqlite:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS faq_knowledge_base (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category VARCHAR(50) NOT NULL,
                    keywords TEXT NOT NULL,
                    question VARCHAR(255) NOT NULL,
                    answer TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS chatbot_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id VARCHAR(64) NULL,
                    user_query TEXT NOT NULL,
                    bot_reply TEXT NOT NULL,
                    matched_category VARCHAR(50) DEFAULT 'General',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS housekeeping_tasks (
                    task_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    room_id INTEGER NOT NULL,
                    assigned_staff VARCHAR(100) NOT NULL,
                    priority VARCHAR(20) NOT NULL DEFAULT 'Medium',
                    status VARCHAR(30) NOT NULL DEFAULT 'Pending',
                    notes TEXT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS digital_room_keys (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guest_id INTEGER NULL,
                    booking_id INTEGER NOT NULL,
                    room_id INTEGER NOT NULL,
                    token_hash VARCHAR(64) NOT NULL UNIQUE,
                    raw_key_preview VARCHAR(20) NULL,
                    activation_time DATETIME NOT NULL,
                    expiry_time DATETIME NOT NULL,
                    status VARCHAR(20) NOT NULL DEFAULT 'active',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
                    FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
                );
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS door_access_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guest_id INTEGER NULL,
                    booking_id INTEGER NULL,
                    room_id INTEGER NOT NULL,
                    access_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    access_status VARCHAR(20) NOT NULL,
                    door_status VARCHAR(20) NOT NULL,
                    access_method VARCHAR(50) DEFAULT 'Mobile Dashboard',
                    failure_reason VARCHAR(255) NULL,
                    FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
                );
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS room_door_status (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    room_id INTEGER NOT NULL UNIQUE,
                    door_status VARCHAR(20) NOT NULL DEFAULT 'LOCKED',
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    auto_lock_at DATETIME NULL,
                    FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
                );
            """)
        else:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS faq_knowledge_base (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    category VARCHAR(50) NOT NULL,
                    keywords TEXT NOT NULL,
                    question VARCHAR(255) NOT NULL,
                    answer TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_faq_category (category)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS chatbot_logs (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    session_id VARCHAR(64) NULL,
                    user_query TEXT NOT NULL,
                    bot_reply TEXT NOT NULL,
                    matched_category VARCHAR(50) DEFAULT 'General',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_chatbot_created (created_at)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS housekeeping_tasks (
                    task_id INT AUTO_INCREMENT PRIMARY KEY,
                    room_id INT NOT NULL,
                    assigned_staff VARCHAR(100) NOT NULL,
                    priority ENUM('Low', 'Medium', 'High', 'Urgent') NOT NULL DEFAULT 'Medium',
                    status ENUM('Pending', 'In Progress', 'Cleaned & Prepped') NOT NULL DEFAULT 'Pending',
                    notes TEXT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    INDEX idx_hk_room (room_id),
                    INDEX idx_hk_status (status)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS digital_room_keys (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    guest_id INT NULL,
                    booking_id INT NOT NULL,
                    room_id INT NOT NULL,
                    token_hash VARCHAR(64) NOT NULL UNIQUE,
                    raw_key_preview VARCHAR(20) NULL,
                    activation_time DATETIME NOT NULL,
                    expiry_time DATETIME NOT NULL,
                    status ENUM('active', 'revoked', 'expired') NOT NULL DEFAULT 'active',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_key_token (token_hash),
                    INDEX idx_key_booking (booking_id),
                    INDEX idx_key_status (status),
                    CONSTRAINT fk_key_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
                    CONSTRAINT fk_key_room FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS door_access_logs (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    guest_id INT NULL,
                    booking_id INT NULL,
                    room_id INT NOT NULL,
                    access_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    access_status ENUM('Granted', 'Denied') NOT NULL,
                    door_status ENUM('Unlocked', 'Locked') NOT NULL,
                    access_method ENUM('Mobile Dashboard', 'Room QR Scan', 'Admin Override', 'NFC Simulation') NOT NULL DEFAULT 'Mobile Dashboard',
                    failure_reason VARCHAR(255) NULL,
                    INDEX idx_door_log_room (room_id),
                    INDEX idx_door_log_time (access_time),
                    CONSTRAINT fk_door_log_room FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS room_door_status (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    room_id INT NOT NULL UNIQUE,
                    door_status ENUM('LOCKED', 'UNLOCKED') NOT NULL DEFAULT 'LOCKED',
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    auto_lock_at DATETIME NULL,
                    INDEX idx_room_door (room_id),
                    CONSTRAINT fk_door_status_room FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

        # Ensure all existing rooms have a row in room_door_status
        cursor.execute("SELECT id FROM rooms;")
        all_rooms = cursor.fetchall()
        for r in all_rooms:
            r_id = r["id"] if isinstance(r, dict) else r[0]
            if is_sqlite:
                cursor.execute("INSERT OR IGNORE INTO room_door_status (room_id, door_status) VALUES (?, 'LOCKED');", (r_id,))
            else:
                cursor.execute("INSERT IGNORE INTO room_door_status (room_id, door_status) VALUES (%s, 'LOCKED');", (r_id,))

        if is_sqlite:
            conn.commit()
        conn.close()
        return True, actions, None
    except Exception as e:
        return False, actions, str(e)


def seed_initial_data_if_empty():
    """
    Populates operational rooms (with base_price, current_price, demand_score),
    bookings, and payments ONLY if the tables are completely empty.
    Ensures dashboard and pricing metrics show real database records instead of zeroes.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        cursor.execute("SELECT COUNT(*) AS cnt FROM rooms;")
        row = cursor.fetchone()
        room_count = row["cnt"] if isinstance(row, dict) else row[0]

        seeded = {"rooms": 0, "bookings": 0, "payments": 0}

        if room_count == 0:
            seed_rooms = [
                ("101", "Standard", 2000.00, 1.00, 2, "Floor 1", "Double Bed", "Available", "Wi-Fi, AC, TV",
                 "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=800&q=80",
                 "Chic standard room with climate control and high-speed Wi-Fi."),
                ("102", "Deluxe", 3000.00, 1.35, 2, "Floor 1", "King Bed", "Occupied", "Wi-Fi, AC, TV, Mini Bar",
                 "https://images.unsplash.com/photo-1566665797739-1674de7a421a?auto=format&fit=crop&w=800&q=80",
                 "Spacious deluxe room with mini bar and 4K smart TV."),
                ("103", "Suite", 5000.00, 1.45, 4, "Floor 1", "King Bed", "Available", "Wi-Fi, AC, TV, Balcony",
                 "https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?auto=format&fit=crop&w=800&q=80",
                 "Luxury suite offering scenic private balcony vistas."),
                ("104", "Standard", 2200.00, 0.95, 2, "Floor 1", "Twin Bed", "Available", "Wi-Fi, AC, TV, Work Desk",
                 "https://images.unsplash.com/photo-1595526114035-0d45ed16cfbf?auto=format&fit=crop&w=800&q=80",
                 "Ergonomic business room with high-speed fiber internet."),
                ("105", "Standard", 2000.00, 1.15, 2, "Floor 1", "Double Bed", "Occupied", "Wi-Fi, AC, TV",
                 "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=800&q=80",
                 "Comfortable double standard room."),
                ("106", "Deluxe", 3200.00, 1.30, 2, "Floor 1", "King Bed", "Occupied", "Wi-Fi, AC, TV, Mini Bar",
                 "https://images.unsplash.com/photo-1566665797739-1674de7a421a?auto=format&fit=crop&w=800&q=80",
                 "Deluxe king room with premium sound isolation."),
                ("107", "Deluxe", 3000.00, 1.25, 2, "Floor 1", "Queen Bed", "Reserved", "Wi-Fi, AC, TV",
                 "https://images.unsplash.com/photo-1566665797739-1674de7a421a?auto=format&fit=crop&w=800&q=80",
                 "Reserved deluxe queen suite with garden view."),
                ("108", "Standard", 2100.00, 1.10, 2, "Floor 1", "Double Bed", "Occupied", "Wi-Fi, AC, TV",
                 "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=800&q=80",
                 "Cozy first-floor standard double room."),
                ("109", "Suite", 5200.00, 1.50, 4, "Floor 1", "King Bed", "Occupied", "Wi-Fi, AC, TV, Balcony",
                 "https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?auto=format&fit=crop&w=800&q=80",
                 "Grand garden suite with two king beds."),
                ("110", "Standard", 2000.00, 0.90, 2, "Floor 1", "Twin Bed", "Maintenance", "Wi-Fi, AC, TV",
                 "https://images.unsplash.com/photo-1595526114035-0d45ed16cfbf?auto=format&fit=crop&w=800&q=80",
                 "Quiet courtyard-facing twin room undergoing routine inspection."),

                ("201", "Deluxe", 3500.00, 1.40, 2, "Floor 2", "King Bed", "Available", "Wi-Fi, AC, TV, Mini Bar, Ocean View",
                 "https://images.unsplash.com/photo-1618773928121-c32242e63f39?auto=format&fit=crop&w=800&q=80",
                 "High-floor deluxe room commanding stunning horizon views."),
                ("202", "Deluxe", 3200.00, 1.30, 3, "Floor 2", "Queen Bed", "Occupied", "Wi-Fi, AC, TV, Mini Bar",
                 "https://images.unsplash.com/photo-1591088398332-8a7791972843?auto=format&fit=crop&w=800&q=80",
                 "Family deluxe room accommodating up to 3 guests."),
                ("203", "Suite", 5500.00, 1.55, 4, "Floor 2", "King Bed", "Available", "Wi-Fi, AC, TV, Balcony, Jacuzzi",
                 "https://images.unsplash.com/photo-1578683010236-d716f9a3f461?auto=format&fit=crop&w=800&q=80",
                 "Luxury suite equipped with hydrotherapy jacuzzi tub."),
                ("204", "Suite", 4800.00, 1.45, 3, "Floor 2", "King Bed", "Occupied", "Wi-Fi, AC, TV, Balcony",
                 "https://images.unsplash.com/photo-1631049307264-da0ec9d70304?auto=format&fit=crop&w=800&q=80",
                 "Corner suite with panoramic skyline vistas."),
                ("205", "Deluxe", 3400.00, 1.25, 2, "Floor 2", "King Bed", "Occupied", "Wi-Fi, AC, TV, Mini Bar",
                 "https://images.unsplash.com/photo-1618773928121-c32242e63f39?auto=format&fit=crop&w=800&q=80",
                 "Second-floor king room with work lounge."),
                ("206", "Deluxe", 3200.00, 1.20, 2, "Floor 2", "Queen Bed", "Occupied", "Wi-Fi, AC, TV",
                 "https://images.unsplash.com/photo-1591088398332-8a7791972843?auto=format&fit=crop&w=800&q=80",
                 "Mid-tier deluxe with rainfall shower."),
                ("207", "Suite", 5300.00, 1.50, 4, "Floor 2", "King Bed", "Occupied", "Wi-Fi, AC, TV, Balcony",
                 "https://images.unsplash.com/photo-1578683010236-d716f9a3f461?auto=format&fit=crop&w=800&q=80",
                 "Premium balcony suite with luxury furnishings."),
                ("208", "Deluxe", 3300.00, 1.05, 2, "Floor 2", "Double Bed", "Available", "Wi-Fi, AC, TV",
                 "https://images.unsplash.com/photo-1618773928121-c32242e63f39?auto=format&fit=crop&w=800&q=80",
                 "Clean double deluxe room ready for check-in."),
                ("209", "Executive Suite", 6800.00, 1.65, 4, "Floor 2", "King Bed", "Occupied", "Wi-Fi, AC, TV, Lounge, Mini Bar",
                 "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=800&q=80",
                 "Spacious executive suite with private lounge."),
                ("210", "Deluxe", 3500.00, 1.35, 3, "Floor 2", "King Bed", "Reserved", "Wi-Fi, AC, TV, Mini Bar",
                 "https://images.unsplash.com/photo-1618773928121-c32242e63f39?auto=format&fit=crop&w=800&q=80",
                 "Reserved deluxe suite for VIP arrival."),

                ("301", "Executive Suite", 7500.00, 1.60, 4, "Floor 3", "King Bed", "Available", "Wi-Fi, AC, TV, Balcony, Jacuzzi, Mini Bar",
                 "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=800&q=80",
                 "Penthouse-level executive retreat with butler service."),
                ("302", "Presidential Suite", 12000.00, 1.85, 6, "Floor 3", "2 King Beds", "Occupied", "Wi-Fi, AC, TV, Balcony, Jacuzzi, Mini Bar, Ocean View",
                 "https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=800&q=80",
                 "Top-floor presidential suite with private terrace."),
                ("303", "Executive Suite", 7200.00, 1.65, 4, "Floor 3", "King Bed", "Occupied", "Wi-Fi, AC, TV, Jacuzzi",
                 "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=800&q=80",
                 "Executive suite with private hot tub."),
                ("304", "Suite", 5500.00, 1.50, 4, "Floor 3", "King Bed", "Occupied", "Wi-Fi, AC, TV, Balcony",
                 "https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?auto=format&fit=crop&w=800&q=80",
                 "Third-floor suite with expansive sun terrace."),
                ("305", "Executive Suite", 7800.00, 1.70, 4, "Floor 3", "King Bed", "Occupied", "Wi-Fi, AC, TV, Balcony, Lounge",
                 "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=800&q=80",
                 "Executive corner suite with luxury living room."),
                ("306", "Deluxe", 3800.00, 1.35, 2, "Floor 3", "King Bed", "Occupied", "Wi-Fi, AC, TV, Mini Bar",
                 "https://images.unsplash.com/photo-1618773928121-c32242e63f39?auto=format&fit=crop&w=800&q=80",
                 "Top-floor king deluxe with panoramic view."),
                ("307", "Suite", 5600.00, 1.45, 3, "Floor 3", "Queen Bed", "Occupied", "Wi-Fi, AC, TV",
                 "https://images.unsplash.com/photo-1578683010236-d716f9a3f461?auto=format&fit=crop&w=800&q=80",
                 "Quiet third-floor sanctuary suite."),
                ("308", "Executive Suite", 7400.00, 1.55, 4, "Floor 3", "King Bed", "Available", "Wi-Fi, AC, TV, Balcony",
                 "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=800&q=80",
                 "Executive suite prepped and ready for check-in."),
                ("309", "Presidential Suite", 12500.00, 1.90, 6, "Floor 3", "2 King Beds", "Occupied", "Wi-Fi, AC, TV, Jacuzzi, Ocean View",
                 "https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=800&q=80",
                 "Grand presidential suite with ocean vistas."),
                ("310", "Executive Suite", 8000.00, 1.75, 4, "Floor 3", "King Bed", "Occupied", "Wi-Fi, AC, TV, Jacuzzi, Balcony",
                 "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=800&q=80",
                 "Sky-high executive suite with VIP terrace."),
            ]

            insert_prefix = "INSERT OR IGNORE INTO" if is_sqlite else "INSERT IGNORE INTO"
            sql_room = f"""
                {insert_prefix} rooms
                (number, type, price, base_price, current_price, demand_score, capacity, floor, bed_type, status, amenities, image, description)
                VALUES ({', '.join([ph] * 13)});
            """
            for r in seed_rooms:
                num, rtype, base_p, d_score, cap, flr, bed, st, am, img, desc = r
                cursor.execute(sql_room, (num, rtype, base_p, base_p, base_p, d_score, cap, flr, bed, st, am, img, desc))
                seeded["rooms"] += 1

        # Seed Bookings if empty
        cursor.execute("SELECT COUNT(*) AS cnt FROM bookings;")
        row = cursor.fetchone()
        booking_count = row["cnt"] if isinstance(row, dict) else row[0]

        if booking_count == 0:
            today = date.today()
            now_dt = datetime.now()
            seed_bookings = [
                ("SG-1089", "Priya Patel", "priya.p@corp.in", "102", "Deluxe", today, today + timedelta(days=3), 10800.00, "Checked-In", now_dt),
                ("SG-1088", "Anand Kulkarni", "anand.k@tech.com", "201", "Deluxe", today, today + timedelta(days=2), 8400.00, "Confirmed", now_dt),
                ("SG-1087", "Rohit Mehta", "rohit.m@global.com", "301", "Executive Suite", today, today + timedelta(days=2), 18500.00, "Checked-In", now_dt - timedelta(days=1)),
                ("SG-1085", "David Jenkins", "djenkins@uktrade.org", "203", "Suite", today, today + timedelta(days=5), 32500.00, "Confirmed", now_dt - timedelta(days=1)),
                ("SG-1084", "Aarav Singhania", "aarav.s@innovate.in", "105", "Standard", today, today + timedelta(days=1), 2400.00, "Confirmed", now_dt - timedelta(days=2)),
                ("SG-1086", "Sneha Verma", "sneha.v@design.co", "101", "Standard", today - timedelta(days=2), today, 4200.00, "Checked-Out", now_dt - timedelta(days=2)),
                ("SG-1083", "Vikram Malhotra", "vikram.m@finance.org", "205", "Deluxe", today - timedelta(days=3), today, 11400.00, "Checked-Out", now_dt - timedelta(days=3)),
                ("SG-1082", "Meera Nair", "meera.nair@media.in", "304", "Suite", today - timedelta(days=4), today, 24800.00, "Checked-Out", now_dt - timedelta(days=4)),
                ("SG-1081", "Kavita Chawla", "kavita.c@horizon.org", "107", "Deluxe", today + timedelta(days=1), today + timedelta(days=4), 10500.00, "Reserved", now_dt - timedelta(days=3)),
                ("SG-1080", "Rajesh Gupta", "rajesh.g@enterprises.in", "210", "Deluxe", today + timedelta(days=2), today + timedelta(days=5), 12600.00, "Reserved", now_dt - timedelta(days=5)),
            ]
            insert_prefix = "INSERT OR IGNORE INTO" if is_sqlite else "INSERT IGNORE INTO"
            sql_bk = f"""
                {insert_prefix} bookings
                (booking_code, guest_name, guest_email, room_number, preferred_room_type, check_in, check_out, total_amount, status, created_at)
                VALUES ({', '.join([ph] * 10)});
            """
            for b in seed_bookings:
                cursor.execute(sql_bk, (
                    b[0], b[1], b[2], b[3], b[4],
                    b[5].isoformat(), b[6].isoformat(), b[7], b[8],
                    b[9].strftime("%Y-%m-%d %H:%M:%S")
                ))
                seeded["bookings"] += 1

        # Seed Payments if empty
        cursor.execute("SELECT COUNT(*) AS cnt FROM payments;")
        row = cursor.fetchone()
        payment_count = row["cnt"] if isinstance(row, dict) else row[0]

        if payment_count == 0:
            today = date.today()
            seed_payments = [
                (1, 10800.00, "Credit Card", "Completed", today),
                (2, 8400.00, "UPI", "Completed", today),
                (3, 18500.00, "Corporate Card", "Completed", today),
                (4, 32500.00, "Net Banking", "Completed", today),
                (5, 2400.00, "Cash", "Completed", today),
                (6, 4200.00, "Credit Card", "Completed", today - timedelta(days=2)),
                (7, 11400.00, "Debit Card", "Completed", today - timedelta(days=3)),
                (8, 24800.00, "Credit Card", "Completed", today - timedelta(days=4)),
            ]
            sql_pay = f"""
                INSERT INTO payments (booking_id, amount, payment_method, payment_status, payment_date)
                VALUES ({', '.join([ph] * 5)});
            """
            for p in seed_payments:
                cursor.execute(sql_pay, (p[0], p[1], p[2], p[3], p[4].isoformat()))
                seeded["payments"] += 1

        # Seed Guests if empty
        cursor.execute("SELECT COUNT(*) AS cnt FROM guests;")
        row = cursor.fetchone()
        guest_count = row["cnt"] if isinstance(row, dict) else row[0]
        seeded["guests"] = 0

        if guest_count == 0:
            seed_guests = [
                ("Priya Patel", "priya.p@corp.in", "+91 98201 44510", "Passport · P8472910", "Platinum VIP"),
                ("Anand Kulkarni", "anand.k@tech.com", "+91 98112 73904", "Aadhaar · XXXX-4821", "Gold Member"),
                ("Rohit Mehta", "rohit.m@global.com", "+91 98900 11823", "Passport · M4920183", "Platinum VIP"),
                ("David Jenkins", "djenkins@uktrade.org", "+44 7700 900412", "UK Passport · 51928401", "Platinum VIP"),
                ("Aarav Singhania", "aarav.s@innovate.in", "+91 99104 55219", "Driving License · MH02", "Silver Member"),
                ("Sneha Verma", "sneha.v@design.co", "+91 97654 22109", "Aadhaar · XXXX-9104", "Standard"),
                ("Vikram Malhotra", "vikram.m@finance.org", "+91 98330 61248", "PAN · ABCDE1234F", "Gold Member"),
                ("Meera Nair", "meera.nair@media.in", "+91 98450 88213", "Passport · K7729012", "Platinum VIP"),
                ("Kavita Chawla", "kavita.c@horizon.org", "+91 98711 30492", "Aadhaar · XXXX-3318", "Gold Member"),
                ("Rajesh Gupta", "rajesh.g@enterprises.in", "+91 98220 77415", "Passport · N6612093", "Gold Member"),
            ]
            insert_prefix = "INSERT OR IGNORE INTO" if is_sqlite else "INSERT IGNORE INTO"
            sql_guest = f"""
                {insert_prefix} guests (name, email, phone, id_proof, vip_tier)
                VALUES ({', '.join([ph] * 5)});
            """
            for g in seed_guests:
                cursor.execute(sql_guest, g)
                seeded["guests"] += 1

        # Seed AI Chatbot FAQ Knowledge Base if empty
        cursor.execute("SELECT COUNT(*) AS cnt FROM faq_knowledge_base;")
        row = cursor.fetchone()
        faq_count = row["cnt"] if isinstance(row, dict) else row[0]
        seeded["faqs"] = 0

        if faq_count == 0:
            seed_faqs = [
                (
                    "Wi-Fi & Internet",
                    "wifi, wi-fi, password, internet, network, hotspot, fiber, login, connect",
                    "What is the hotel Wi-Fi password?",
                    "Complimentary 1 Gbps Fiber Wi-Fi is available property-wide. Connect to network 'StayGenius_Guest_5G' using password 'LuxuryStay2026' (or enter your Room Number + Last Name on the captive portal)."
                ),
                (
                    "Check-in & Check-out",
                    "check-in, checkin, check-out, checkout, rules, late checkout, early checkin, timing, arrival, departure",
                    "What are the check-in and check-out timings and rules?",
                    "Standard Check-In begins at 2:00 PM and Check-Out is by 11:00 AM. Express digital checkout is available at the front desk. Late check-out up to 2:00 PM is complimentary for Gold & Platinum VIP guests (subject to availability); extensions until 6:00 PM incur a 50% day-use charge."
                ),
                (
                    "Restaurant & Dining",
                    "restaurant, breakfast, lunch, dinner, buffet, dining, food, timings, open, cafe, bar, lounge",
                    "What are the restaurant and breakfast buffet timings?",
                    "Our signature restaurant 'The Royal Pavilion' serves daily from 6:30 AM to 11:00 PM. Complimentary Luxury Breakfast Buffet is served from 7:00 AM to 10:30 AM. The Rooftop Sky Lounge & Bar is open from 5:00 PM to 1:00 AM."
                ),
                (
                    "Room Service",
                    "room service, menu, order food, in-room dining, midnight, snacks, coffee, tea, butler",
                    "How do I order from the room service menu?",
                    "24/7 In-Room Dining is available by dialing Extension '0' or '200' from your suite telephone. Highlights include Artisanal North/South Indian Platters, Wood-Fired Pizza, Continental Grill, Fresh Cold-Pressed Juices, and Midnight Comfort Bowls—delivered in under 25 minutes."
                ),
                (
                    "Pool, Spa & Gym",
                    "pool, swimming, spa, massage, gym, fitness, wellness, sauna, jacuzzi",
                    "What are the Pool, Spa, and Fitness Center hours?",
                    "The heated Infinity Pool is open daily from 6:00 AM to 10:00 PM. Our 24/7 TechnoGym Fitness Studio is accessible anytime with your room keycard. 'Aura Luxury Spa' operates from 9:00 AM to 9:00 PM (advance booking recommended)."
                ),
                (
                    "Airport & Parking",
                    "airport, pickup, shuttle, cab, taxi, transfer, parking, valet, car",
                    "Do you offer airport pickup and valet parking?",
                    "Yes! We provide 24/7 chauffeur-driven luxury airport transfers (₹1,200 one-way; complimentary for Executive & Presidential Suite guests). Covered Valet Parking is complimentary for all resident guests."
                ),
                (
                    "Cancellation Policy",
                    "cancel, cancellation, refund, modify, reschedule, policy",
                    "What is your cancellation and refund policy?",
                    "Free cancellation is available up to 24 hours prior to your scheduled check-in date with a 100% refund. Cancellations within 24 hours of check-in attract a 1-night retention charge."
                ),
                (
                    "Housekeeping & Amenities",
                    "housekeeping, cleaning, clean, towel, laundry, iron, extra bed, pillow, amenities, pet",
                    "How do I request housekeeping, laundry, or an extra bed?",
                    "Daily housekeeping runs from 9:00 AM to 4:00 PM, with evening turndown service at 6:30 PM. Dial '300' for instant extra towels, pillows, or express 4-hour laundry. Rollaway extra beds are available at ₹1,000/night."
                ),
            ]
            sql_faq = f"""
                INSERT INTO faq_knowledge_base (category, keywords, question, answer)
                VALUES ({ph}, {ph}, {ph}, {ph});
            """
            for f in seed_faqs:
                cursor.execute(sql_faq, f)
                seeded["faqs"] += 1

        # Seed Smart Housekeeping Tasks if empty
        cursor.execute("SELECT COUNT(*) AS cnt FROM housekeeping_tasks;")
        row = cursor.fetchone()
        hk_count = row["cnt"] if isinstance(row, dict) else row[0]
        seeded["housekeeping_tasks"] = 0

        if hk_count == 0:
            cursor.execute("SELECT id, number, status FROM rooms ORDER BY number ASC;")
            all_r = cursor.fetchall()
            room_by_num = {
                str(r["number"] if isinstance(r, dict) else r[1]): (r["id"] if isinstance(r, dict) else r[0])
                for r in all_r
            }
            seed_hk = [
                ("110", "Ramesh Verma", "Urgent", "Pending", "AC filter inspection & deep sanitization before reopening."),
                ("102", "Sunita Devi", "High", "In Progress", "Occupied guest requested fresh linens & minibar restock."),
                ("204", "Kavita Joshi", "High", "Pending", "VIP corner suite balcony wash & evening turndown prep."),
                ("302", "Arjun Nair", "Medium", "In Progress", "Presidential Suite hydrotherapy jacuzzi sanitization."),
                ("101", "Meena Kumari", "Low", "Cleaned & Prepped", "Passed 40-point hygiene audit; ready for immediate check-in."),
                ("201", "Ramesh Verma", "Medium", "Cleaned & Prepped", "Sanitized & scented; welcome amenities placed."),
            ]
            sql_hk = f"""
                INSERT INTO housekeeping_tasks (room_id, assigned_staff, priority, status, notes)
                VALUES ({ph}, {ph}, {ph}, {ph}, {ph});
            """
            for r_num, staff, prio, st, note in seed_hk:
                rid = room_by_num.get(r_num)
                if rid:
                    cursor.execute(sql_hk, (rid, staff, prio, st, note))
                    seeded["housekeeping_tasks"] += 1

        # Seed Default Admin User if users table is empty
        try:
            cursor.execute("SELECT COUNT(*) AS cnt FROM users;")
            urow = cursor.fetchone()
            user_count = urow["cnt"] if isinstance(urow, dict) else urow[0]
            if user_count == 0:
                insert_prefix = "INSERT OR IGNORE INTO" if is_sqlite else "INSERT IGNORE INTO"
                cursor.execute(
                    f"{insert_prefix} users (name, email, password_hash, role) VALUES ({ph}, {ph}, {ph}, {ph});",
                    ("Alexander Wright", "admin@staygenius.com", "Admin@123", "General Manager & ERP Admin")
                )
        except Exception:
            pass

        if is_sqlite:
            conn.commit()
        conn.close()
        return True, seeded, None
    except Exception as e:
        return False, None, str(e)


# -----------------------------------------------------------------------------
# REAL DATABASE CALCULATIONS & AGGREGATIONS
# -----------------------------------------------------------------------------

def fetch_dashboard_summary():
    """
    Calculates all 8 core dashboard statistics directly from real database records.
    Returns: (success: bool, data: dict or None, error: str or None)
    """
    global _last_sync_timestamp
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        curdate_expr = "date('now')" if is_sqlite else "CURDATE()"

        # Query 1: Total Rooms
        cursor.execute("SELECT COUNT(*) AS total_rooms FROM rooms;")
        row = cursor.fetchone()
        total_rooms = row["total_rooms"] if isinstance(row, dict) else row[0]

        # Query 2: Available Rooms
        cursor.execute("SELECT COUNT(*) AS available_rooms FROM rooms WHERE status = 'Available';")
        row = cursor.fetchone()
        available_rooms = row["available_rooms"] if isinstance(row, dict) else row[0]

        # Query 3: Occupied Rooms
        cursor.execute("SELECT COUNT(*) AS occupied_rooms FROM rooms WHERE status = 'Occupied';")
        row = cursor.fetchone()
        occupied_rooms = row["occupied_rooms"] if isinstance(row, dict) else row[0]

        # Query 4: Reserved Rooms
        cursor.execute("SELECT COUNT(*) AS reserved_rooms FROM rooms WHERE status = 'Reserved';")
        row = cursor.fetchone()
        reserved_rooms = row["reserved_rooms"] if isinstance(row, dict) else row[0]

        # Query 5: Maintenance Rooms
        cursor.execute("SELECT COUNT(*) AS maintenance_rooms FROM rooms WHERE status = 'Maintenance';")
        row = cursor.fetchone()
        maintenance_rooms = row["maintenance_rooms"] if isinstance(row, dict) else row[0]

        # Query 6: Total Bookings
        cursor.execute("SELECT COUNT(*) AS total_bookings FROM bookings;")
        row = cursor.fetchone()
        total_bookings = row["total_bookings"] if isinstance(row, dict) else row[0]

        # Query 7: Today's Check-ins
        cursor.execute(f"""
            SELECT COUNT(*) AS today_checkins
            FROM bookings
            WHERE DATE(check_in) = {curdate_expr} AND status != 'Cancelled';
        """)
        row = cursor.fetchone()
        today_checkins = row["today_checkins"] if isinstance(row, dict) else row[0]

        # Query 8: Today's Check-outs
        cursor.execute(f"""
            SELECT COUNT(*) AS today_checkouts
            FROM bookings
            WHERE DATE(check_out) = {curdate_expr} AND status != 'Cancelled';
        """)
        row = cursor.fetchone()
        today_checkouts = row["today_checkouts"] if isinstance(row, dict) else row[0]

        # Query 9: Total Revenue (from completed / successful payments)
        cursor.execute("""
            SELECT COALESCE(SUM(amount), 0) AS total_revenue
            FROM payments
            WHERE payment_status IN ('Completed', 'SUCCESS', 'Paid');
        """)
        row = cursor.fetchone()
        total_revenue = float(row["total_revenue"] if isinstance(row, dict) else row[0])

        # Occupancy Percentage Calculations
        safe_total = total_rooms if total_rooms > 0 else 1
        occupied_pct = round((occupied_rooms / safe_total) * 100, 1)
        available_pct = round((available_rooms / safe_total) * 100, 1)
        reserved_pct = round((reserved_rooms / safe_total) * 100, 1)
        maintenance_pct = round((maintenance_rooms / safe_total) * 100, 1)

        conn.close()
        _last_sync_timestamp = datetime.now()

        return True, {
            "total_rooms": total_rooms,
            "available_rooms": available_rooms,
            "occupied_rooms": occupied_rooms,
            "reserved_rooms": reserved_rooms,
            "maintenance_rooms": maintenance_rooms,
            "total_bookings": total_bookings,
            "today_checkins": today_checkins,
            "today_checkouts": today_checkouts,
            "total_revenue": total_revenue,
            "total_revenue_formatted": f"₹{int(total_revenue):,}",
            "occupancy_breakdown": {
                "total": total_rooms,
                "occupied": occupied_rooms,
                "available": available_rooms,
                "reserved": reserved_rooms,
                "maintenance": maintenance_rooms,
                "occupied_percentage": occupied_pct,
                "available_percentage": available_pct,
                "reserved_percentage": reserved_pct,
                "maintenance_percentage": maintenance_pct
            },
            "last_synced": _last_sync_timestamp.strftime("%d %b %Y, %I:%M:%S %p")
        }, None

    except Exception as err:
        return False, None, str(err)


def fetch_single_metric(query, key_name):
    """Executes a scalar count query safely and returns value or error."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        if is_sqlite and "CURDATE()" in query:
            query = query.replace("CURDATE()", "date('now')")
        cursor.execute(query)
        row = cursor.fetchone()
        conn.close()
        val = row[key_name] if isinstance(row, dict) else row[0]
        return True, val, None
    except Exception as e:
        return False, None, str(e)


def fetch_weekly_booking_stats():
    """
    Returns weekly booking trend for Chart.js based on actual database records.
    Fully compatible with MySQL 8 (ONLY_FULL_GROUP_BY safe) and SQLite.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)

        days_map = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        confirmed_by_day = {d: 0 for d in days_map}
        checkins_by_day = {d: 0 for d in days_map}

        if is_sqlite:
            cursor.execute("""
                SELECT DATE(created_at) AS b_date, COUNT(*) AS confirmed_count
                FROM bookings
                WHERE DATE(created_at) >= date('now', '-6 days')
                GROUP BY DATE(created_at)
                ORDER BY b_date ASC;
            """)
            rows = cursor.fetchall()

            cursor.execute("""
                SELECT DATE(check_in) AS cin_date, COUNT(*) AS checkin_count
                FROM bookings
                WHERE DATE(check_in) >= date('now', '-6 days')
                GROUP BY DATE(check_in)
                ORDER BY cin_date ASC;
            """)
            cin_rows = cursor.fetchall()
        else:
            cursor.execute("""
                SELECT DATE(created_at) AS b_date, COUNT(*) AS confirmed_count
                FROM bookings
                WHERE created_at >= DATE_SUB(CURDATE(), INTERVAL 6 DAY)
                GROUP BY DATE(created_at)
                ORDER BY b_date ASC;
            """)
            rows = cursor.fetchall()

            cursor.execute("""
                SELECT DATE(check_in) AS cin_date, COUNT(*) AS checkin_count
                FROM bookings
                WHERE check_in >= DATE_SUB(CURDATE(), INTERVAL 6 DAY)
                GROUP BY DATE(check_in)
                ORDER BY cin_date ASC;
            """)
            cin_rows = cursor.fetchall()

        conn.close()

        def _date_to_day(val):
            if val is None:
                return None
            if isinstance(val, str):
                return datetime.strptime(val[:10], "%Y-%m-%d").strftime("%a")
            return val.strftime("%a")

        for r in rows:
            date_val = r["b_date"] if isinstance(r, dict) else r[0]
            count = r["confirmed_count"] if isinstance(r, dict) else r[1]
            day = _date_to_day(date_val)
            if day in confirmed_by_day:
                confirmed_by_day[day] += int(count)

        for r in cin_rows:
            date_val = r["cin_date"] if isinstance(r, dict) else r[0]
            count = r["checkin_count"] if isinstance(r, dict) else r[1]
            day = _date_to_day(date_val)
            if day in checkins_by_day:
                checkins_by_day[day] += int(count)

        return True, {
            "labels": days_map,
            "confirmed_bookings": [confirmed_by_day[d] for d in days_map],
            "checkins_completed": [checkins_by_day[d] for d in days_map]
        }, None

    except Exception as e:
        return False, None, str(e)


# -----------------------------------------------------------------------------
# BOOKINGS QUERIES
# -----------------------------------------------------------------------------

def insert_booking_request(booking_data):
    """Save a public guest request as Pending; room assignment stays with admin."""
    required = ("guest_name", "guest_email", "check_in", "check_out", "preferred_room_type")
    if any(not str(booking_data.get(key, "")).strip() for key in required):
        return False, None, "Please complete all required booking fields."

    conn = None
    try:
        check_in = date.fromisoformat(str(booking_data["check_in"]))
        check_out = date.fromisoformat(str(booking_data["check_out"]))
        if check_out <= check_in:
            return False, None, "Check-out date must be after check-in date."
        if check_in < date.today():
            return False, None, "Check-in date cannot be in the past."

        booking_code = f"SG-{datetime.now():%Y%m%d}-{secrets.token_hex(3).upper()}"
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        placeholder = "?" if is_sqlite else "%s"
        sql = f"""INSERT INTO bookings
            (booking_code, guest_name, guest_email, room_number, check_in, check_out,
             total_amount, status, preferred_room_type, special_requests)
            VALUES ({', '.join([placeholder] * 10)})"""
        cursor.execute(sql, (
            booking_code,
            str(booking_data["guest_name"]).strip(),
            str(booking_data["guest_email"]).strip().lower(),
            None,
            check_in.isoformat(),
            check_out.isoformat(),
            0,
            "Pending",
            str(booking_data["preferred_room_type"]).strip(),
            str(booking_data.get("special_requests", "")).strip() or None
        ))
        if is_sqlite:
            conn.commit()
        booking_id = cursor.lastrowid
        conn.close()
        return True, {"id": str(booking_id), "booking_code": booking_code, "status": "Pending"}, None
    except Exception as e:
        if conn:
            try:
                conn.close()
            except Exception:
                pass
        return False, None, str(e)


def create_confirmed_booking(booking_data):
    """
    Full live booking creation in MySQL (`staygenius_db`):
    1. Validates guest details, phone, and check-in / check-out dates.
    2. Allocates an Available room matching room_id or room_category from `rooms`.
    3. Inserts booking into `bookings` with real nights * dynamic price total.
    4. Automatically updates the room status in `rooms` to 'Occupied' (check-in today)
       or 'Reserved' (future check-in).
    5. Upserts guest profile into `guests` so Guest Directory immediately displays them.
    6. Records corresponding payment entry in `payments`.
    """
    guest_name = str(booking_data.get("guest_name") or "").strip()
    guest_email = str(booking_data.get("email") or booking_data.get("guest_email") or "").strip().lower()
    guest_phone = str(booking_data.get("phone") or booking_data.get("guest_phone") or "").strip() or "Not Provided"
    room_category = str(
        booking_data.get("room_category")
        or booking_data.get("preferred_room_type")
        or "Standard"
    ).strip()
    room_id_raw = booking_data.get("room_id")
    special_requests = str(booking_data.get("special_requests") or "").strip() or None

    if not guest_name or not guest_email or not booking_data.get("check_in") or not booking_data.get("check_out"):
        return False, None, "Guest Name, Email, Check-in Date, and Check-out Date are required."

    conn = None
    try:
        check_in = date.fromisoformat(str(booking_data["check_in"])[:10])
        check_out = date.fromisoformat(str(booking_data["check_out"])[:10])
        if check_out <= check_in:
            return False, None, "Check-out date must be after check-in date."
        if check_in < date.today():
            return False, None, "Check-in date cannot be in the past."

        nights = max(1, (check_out - check_in).days)
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        # 1. Allocate a strictly Available room from `rooms`
        allocated_room = None
        if room_id_raw:
            try:
                cursor.execute(f"SELECT * FROM rooms WHERE id = {ph} AND status = 'Available' LIMIT 1;", (int(room_id_raw),))
                row = cursor.fetchone()
                if row:
                    cand = _normalize_room_row(row)
                    # Verify no overlapping booking exists for this room
                    cursor.execute(f"""
                        SELECT id FROM bookings
                        WHERE room_number = {ph}
                          AND status NOT IN ('Cancelled', 'Expired', 'Payment Failed')
                          AND NOT (check_out <= {ph} OR check_in >= {ph})
                        LIMIT 1;
                    """, (str(cand["number"]), check_in.isoformat(), check_out.isoformat()))
                    conflict = cursor.fetchone()
                    if not conflict:
                        allocated_room = cand
            except Exception:
                pass

        if not allocated_room:
            # Match exact category name or prefix (e.g., 'Deluxe' inside 'Deluxe King Room')
            norm_cat = room_category.split("(")[0].strip()
            known_types = ["Presidential Suite", "Executive Suite", "Suite", "Deluxe", "Standard"]
            matched_type = next((t for t in known_types if t.lower() in norm_cat.lower()), norm_cat)

            cursor.execute(f"""
                SELECT * FROM rooms
                WHERE status = 'Available'
                  AND type = {ph}
                  AND number NOT IN (
                      SELECT DISTINCT room_number FROM bookings
                      WHERE room_number IS NOT NULL
                        AND status NOT IN ('Cancelled', 'Expired', 'Payment Failed')
                        AND NOT (check_out <= {ph} OR check_in >= {ph})
                  )
                ORDER BY CAST(number AS UNSIGNED) ASC, number ASC
                LIMIT 1;
            """, (matched_type, check_in.isoformat(), check_out.isoformat()))
            row = cursor.fetchone()
            if row:
                allocated_room = _normalize_room_row(row)
            else:
                # Fallback to any strictly Available room with no date conflicts
                cursor.execute(f"""
                    SELECT * FROM rooms
                    WHERE status = 'Available'
                      AND number NOT IN (
                          SELECT DISTINCT room_number FROM bookings
                          WHERE room_number IS NOT NULL
                            AND status NOT IN ('Cancelled', 'Expired', 'Payment Failed')
                            AND NOT (check_out <= {ph} OR check_in >= {ph})
                      )
                    ORDER BY CAST(number AS UNSIGNED) ASC, number ASC
                    LIMIT 1;
                """, (check_in.isoformat(), check_out.isoformat()))
                row = cursor.fetchone()
                if row:
                    allocated_room = _normalize_room_row(row)

        if not allocated_room:
            if conn:
                conn.close()
            return False, None, "No available rooms match your selection for the chosen dates. All rooms are currently occupied, reserved, or under maintenance."

        booking_code = f"SG-{datetime.now():%m%d}-{secrets.token_hex(2).upper()}"
        is_today_checkin = (check_in == date.today())

        assigned_room_num = allocated_room["number"]
        assigned_room_type = allocated_room["type"]
        nightly_rate = float(allocated_room["current_price"] or allocated_room["price"] or 2500.0)
        total_amount = round(nightly_rate * nights, 2)
        new_room_status = "Occupied" if is_today_checkin else "Reserved"
        booking_status = "Checked-In" if is_today_checkin else "Reserved"

        # 2. Update room status in `rooms`
        cursor.execute(
            f"UPDATE rooms SET status = {ph} WHERE id = {ph};",
            (new_room_status, int(allocated_room["id"]))
        )

        # 3. Insert new booking record into `bookings`
        sql_bk = f"""
            INSERT INTO bookings
            (booking_code, guest_name, guest_email, room_number, preferred_room_type,
             special_requests, check_in, check_out, total_amount, status)
            VALUES ({', '.join([ph] * 10)});
        """
        cursor.execute(sql_bk, (
            booking_code,
            guest_name,
            guest_email,
            assigned_room_num,
            assigned_room_type,
            special_requests,
            check_in.isoformat(),
            check_out.isoformat(),
            total_amount,
            booking_status
        ))
        booking_id = cursor.lastrowid

        # 4. Upsert guest profile into `guests` so Guest Directory shows them immediately
        cursor.execute(f"SELECT id FROM guests WHERE email = {ph} LIMIT 1;", (guest_email,))
        existing_guest = cursor.fetchone()
        if existing_guest:
            gid = existing_guest["id"] if isinstance(existing_guest, dict) else existing_guest[0]
            if guest_phone and guest_phone != "Not Provided":
                cursor.execute(
                    f"UPDATE guests SET name = {ph}, phone = {ph} WHERE id = {ph};",
                    (guest_name, guest_phone, int(gid))
                )
        else:
            vip_tier = "Gold Member" if total_amount >= 10000 else "Standard"
            cursor.execute(
                f"INSERT INTO guests (name, email, phone, id_proof, vip_tier) VALUES ({ph}, {ph}, {ph}, {ph}, {ph});",
                (guest_name, guest_email, guest_phone, "Check-in Verification", vip_tier)
            )

        # 5. Record payment entry in `payments` if room was allocated
        if allocated_room and total_amount > 0:
            pay_status = "Completed" if is_today_checkin else "Pending"
            cursor.execute(
                f"""INSERT INTO payments (booking_id, amount, payment_method, payment_status, payment_date)
                    VALUES ({ph}, {ph}, {ph}, {ph}, {ph});""",
                (booking_id, total_amount, "Online Booking", pay_status, date.today().isoformat())
            )

        if is_sqlite:
            conn.commit()
        conn.close()

        return True, {
            "id": booking_id,
            "booking_code": booking_code,
            "guest_name": guest_name,
            "guest_email": guest_email,
            "guest_phone": guest_phone,
            "room_number": assigned_room_num,
            "room_type": assigned_room_type,
            "room_status": new_room_status,
            "booking_status": booking_status,
            "check_in": check_in.isoformat(),
            "check_out": check_out.isoformat(),
            "nights": nights,
            "total_amount": total_amount,
            "total_amount_formatted": f"₹{int(round(total_amount)):,}"
        }, None

    except Exception as e:
        if conn:
            try:
                conn.close()
            except Exception:
                pass
        return False, None, str(e)


def fetch_system_notifications(limit=8):
    """
    Fetches live system & booking alerts directly from MySQL for the dashboard
    notification bell dropdown.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(f"""
            SELECT booking_code, guest_name, room_number, preferred_room_type,
                   total_amount, status, check_in, created_at
            FROM bookings
            ORDER BY id DESC
            LIMIT {int(limit)};
        """)
        recent_bks = [dict(r) for r in cursor.fetchall()]

        cursor.execute("SELECT COUNT(*) AS avail FROM rooms WHERE status = 'Available';")
        r_av = cursor.fetchone()
        avail_count = int(r_av["avail"] if isinstance(r_av, dict) else r_av[0])

        cursor.execute("SELECT COUNT(*) AS occ FROM rooms WHERE status = 'Occupied';")
        r_oc = cursor.fetchone()
        occ_count = int(r_oc["occ"] if isinstance(r_oc, dict) else r_oc[0])

        conn.close()

        notifications = []
        for b in recent_bks[:5]:
            code = b.get("booking_code") or "SG"
            gname = b.get("guest_name") or "Guest"
            rnum = b.get("room_number")
            status = b.get("status") or "Confirmed"
            amt = float(b.get("total_amount") or 0)
            room_txt = f"Room {rnum}" if rnum else (b.get("preferred_room_type") or "Suite")

            if status == "Checked-In":
                kind = "checkin"
                title = f"Guest Check-In · #{code}"
                msg = f"{gname} checked into {room_txt} (₹{int(amt):,})."
            elif status in ("Reserved", "Confirmed"):
                kind = "revenue"
                title = f"New Reservation · #{code}"
                msg = f"{gname} reserved {room_txt} for {str(b.get('check_in'))[:10]} (₹{int(amt):,})."
            else:
                kind = "alert"
                title = f"Booking {status} · #{code}"
                msg = f"{gname} · {room_txt} (₹{int(amt):,})."

            notifications.append({
                "type": kind,
                "title": title,
                "message": msg,
                "time": str(b.get("created_at") or "Live")[:16]
            })

        # Add live MySQL & inventory status notice
        notifications.append({
            "type": "alert",
            "title": "Live Inventory Monitor",
            "message": f"{avail_count} rooms available · {occ_count} rooms occupied in MySQL (staygenius_db).",
            "time": datetime.now().strftime("%I:%M %p")
        })

        return True, notifications, None
    except Exception as e:
        return False, [], str(e)


def fetch_recent_bookings(limit=50, status_filter=None):
    """Fetches recent booking requests from MySQL database."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        where_clause = ""
        params = []
        if status_filter and status_filter.lower() != "all":
            where_clause = f"WHERE status = {ph}"
            params.append(status_filter)

        query = f"""
            SELECT id, booking_code, guest_name, guest_email, room_number,
                   check_in, check_out, total_amount, status, created_at,
                   preferred_room_type, special_requests
            FROM bookings
            {where_clause}
            ORDER BY id DESC
            LIMIT {int(limit)};
        """
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        conn.close()

        records = []
        for r in rows:
            get = (lambda key, idx=None: r.get(key)) if isinstance(r, dict) else (lambda key, idx=None: r[idx] if idx is not None else None)
            room_num = get("room_number")
            pref_type = get("preferred_room_type")
            records.append({
                "id": str(get("id")),
                "booking_code": get("booking_code"),
                "guest_name": get("guest_name"),
                "guest_email": get("guest_email"),
                "room_number": str(room_num) if room_num else (f"Pending ({pref_type})" if pref_type else "Unassigned"),
                "check_in": str(get("check_in")),
                "check_out": str(get("check_out")),
                "amount": float(get("total_amount") or 0),
                "status": get("status"),
                "preferred_room_type": pref_type or "",
                "special_requests": get("special_requests") or ""
            })
        return True, records, None
    except Exception as e:
        return False, None, str(e)


# -----------------------------------------------------------------------------
# ROOMS & PHASE 2 DYNAMIC PRICING CRUD QUERIES
# -----------------------------------------------------------------------------

def _normalize_room_row(r):
    """Converts a DB room row (dict or sqlite3.Row) into a clean JSON-serializable dict."""
    row = dict(r)
    price = float(row.get("price") or 0)
    base_price = float(row.get("base_price") or price)
    current_price = float(row.get("current_price") or price)
    demand_score = float(row.get("demand_score") if row.get("demand_score") is not None else 1.0)

    surge_pct = round(((current_price - base_price) / base_price) * 100, 1) if base_price > 0 else 0.0
    price_delta = round(current_price - base_price, 2)

    raw_amenities = row.get("amenities") or ""
    if isinstance(raw_amenities, str):
        amenities_list = [a.strip() for a in raw_amenities.split(",") if a.strip()]
    elif isinstance(raw_amenities, list):
        amenities_list = raw_amenities
    else:
        amenities_list = []

    return {
        "id": row.get("id"),
        "number": str(row.get("number") or ""),
        "type": row.get("type") or "Standard",
        "price": current_price,
        "base_price": base_price,
        "current_price": current_price,
        "demand_score": round(demand_score, 2),
        "surge_pct": surge_pct,
        "price_delta": price_delta,
        "capacity": int(row.get("capacity") or 2),
        "floor": row.get("floor") or "Floor 1",
        "bed_type": row.get("bed_type") or "Double Bed",
        "bedType": row.get("bed_type") or "Double Bed",
        "status": row.get("status") or "Available",
        "amenities": amenities_list,
        "amenities_str": ", ".join(amenities_list),
        "image": row.get("image") or "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=800&q=80",
        "description": row.get("description") or ""
    }


def format_room_category_display(room_type):
    """Formats category cleanly: e.g. Standard Room, Deluxe Room, Luxury Suite."""
    rt = str(room_type or "").strip()
    if rt.lower() == "standard":
        return "Standard Room"
    elif rt.lower() == "deluxe":
        return "Deluxe Room"
    elif rt.lower() in ("suite", "luxury suite"):
        return "Luxury Suite"
    elif rt.lower() in ("executive", "executive suite"):
        return "Executive Suite"
    elif rt.lower() in ("presidential", "presidential suite"):
        return "Presidential Suite"
    elif "room" not in rt.lower() and "suite" not in rt.lower():
        return f"{rt} Room"
    return rt


def fetch_room_status_counts():
    """
    Queries real-time room status counts from MySQL 'staygenius_db':
    Available, Occupied, Reserved, Maintenance, Total, and Occupancy percentage.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                COUNT(*) AS total_rooms,
                SUM(CASE WHEN status = 'Available' THEN 1 ELSE 0 END) AS available_rooms,
                SUM(CASE WHEN status = 'Occupied' THEN 1 ELSE 0 END) AS occupied_rooms,
                SUM(CASE WHEN status = 'Reserved' THEN 1 ELSE 0 END) AS reserved_rooms,
                SUM(CASE WHEN status IN ('Maintenance', 'Out of Order') THEN 1 ELSE 0 END) AS maintenance_rooms
            FROM rooms;
        """)
        row = cursor.fetchone()
        conn.close()

        def _val(k, idx):
            if isinstance(row, dict):
                return int(row.get(k) or 0)
            return int(row[idx] or 0) if row else 0

        total = _val("total_rooms", 0)
        avail = _val("available_rooms", 1)
        occ = _val("occupied_rooms", 2)
        res = _val("reserved_rooms", 3)
        maint = _val("maintenance_rooms", 4)
        safe_total = total if total > 0 else 1
        occ_pct = round((occ / safe_total) * 100, 1)

        return True, {
            "total": total,
            "available": avail,
            "occupied": occ,
            "reserved": res,
            "maintenance": maint,
            "occupied_pct": occ_pct
        }, None
    except Exception as e:
        return False, {
            "total": 30,
            "available": 0,
            "occupied": 25,
            "reserved": 5,
            "maintenance": 0,
            "occupied_pct": 83.3
        }, str(e)


def fetch_available_rooms(check_in_str=None, check_out_str=None):
    """
    Fetches real available rooms from MySQL database ('staygenius_db').
    - Strictly excludes any room whose current status is NOT 'Available'
      (e.g. Occupied, Reserved, Maintenance, Out of Order).
    - If check_in and check_out are provided:
      Filters out any room with an overlapping active/confirmed/pending booking
      across the selected date range.
    - If dates are not provided:
      Excludes rooms currently occupied/booked for today.
    - Formats each option display cleanly: "<Room Number> – <Room Category>"
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        cin = None
        cout = None
        if check_in_str and check_out_str:
            try:
                cin = date.fromisoformat(str(check_in_str)[:10])
                cout = date.fromisoformat(str(check_out_str)[:10])
                if cout <= cin:
                    cin, cout = None, None
            except Exception:
                cin, cout = None, None

        if cin and cout:
            query = f"""
                SELECT id, number, type, status, price, current_price, capacity, floor, bed_type
                FROM rooms
                WHERE status = 'Available'
                  AND number NOT IN (
                      SELECT DISTINCT room_number FROM bookings
                      WHERE room_number IS NOT NULL
                        AND status NOT IN ('Cancelled', 'Expired', 'Payment Failed')
                        AND NOT (check_out <= {ph} OR check_in >= {ph})
                  )
                ORDER BY CAST(number AS UNSIGNED) ASC, number ASC;
            """
            cursor.execute(query, (cin.isoformat(), cout.isoformat()))
        else:
            curdate_expr = "DATE('now')" if is_sqlite else "CURDATE()"
            query = f"""
                SELECT id, number, type, status, price, current_price, capacity, floor, bed_type
                FROM rooms
                WHERE status = 'Available'
                  AND number NOT IN (
                      SELECT DISTINCT room_number FROM bookings
                      WHERE room_number IS NOT NULL
                        AND status NOT IN ('Cancelled', 'Expired', 'Payment Failed')
                        AND check_in <= {curdate_expr} AND check_out > {curdate_expr}
                  )
                ORDER BY CAST(number AS UNSIGNED) ASC, number ASC;
            """
            cursor.execute(query)

        rows = cursor.fetchall()
        conn.close()

        results = []
        for r in rows:
            norm = _normalize_room_row(r)
            norm["display_category"] = format_room_category_display(norm["type"])
            norm["display_label"] = f"Room {norm['number']} – {norm['display_category']}"
            results.append(norm)

        return True, results, None

    except Exception as e:
        return False, [], str(e)


def fetch_all_rooms():
    """Fetches all rooms with Phase 2 pricing fields ordered by room number from MySQL."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM rooms ORDER BY number ASC;")
        rows = cursor.fetchall()
        conn.close()
        return True, [_normalize_room_row(r) for r in rows], None
    except Exception as e:
        return False, None, str(e)


def insert_room(room_data):
    """
    Inserts a newly created room into the database with Phase 2 dynamic pricing columns.
    Requires: number, type, price/base_price, capacity, floor, status.
    """
    try:
        number = str(room_data.get("number", "")).strip()
        room_type = str(room_data.get("type", "")).strip()
        base_price = float(room_data.get("base_price") or room_data.get("price") or 0)
        demand_score = float(room_data.get("demand_score") or 1.0)
        demand_score = max(0.5, min(2.5, demand_score))
        capacity = int(room_data.get("capacity", 2))
        floor = str(room_data.get("floor", "Floor 1")).strip()
        status = str(room_data.get("status", "Available")).strip()
        bed_type = str(room_data.get("bed_type") or room_data.get("bedType") or "Double Bed").strip()
        amenities = room_data.get("amenities", "")
        if isinstance(amenities, list):
            amenities = ", ".join(amenities)
        image = str(room_data.get("image", "")).strip() or "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=800&q=80"
        description = str(room_data.get("description", "")).strip() or f"Luxury {room_type} room on {floor}."

        if not number or not room_type or base_price <= 0 or capacity <= 0 or not floor or not status:
            return False, None, "All fields (Room Number, Type, Base Price, Capacity, Floor, Status) are required and must be valid."

        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        # Check duplicate
        cursor.execute(f"SELECT id FROM rooms WHERE number = {ph};", (number,))
        if cursor.fetchone():
            conn.close()
            return False, None, f"Room Number {number} already exists in the database."

        sql = f"""
            INSERT INTO rooms
            (number, type, price, base_price, current_price, demand_score, capacity, floor, bed_type, status, amenities, image, description)
            VALUES ({', '.join([ph] * 13)});
        """
        cursor.execute(sql, (
            number, room_type, base_price, base_price, base_price, demand_score,
            capacity, floor, bed_type, status, amenities, image, description
        ))
        if is_sqlite:
            conn.commit()
        room_id = cursor.lastrowid
        conn.close()

        return True, {
            "id": room_id,
            "number": number,
            "type": room_type,
            "price": base_price,
            "base_price": base_price,
            "current_price": base_price,
            "demand_score": demand_score,
            "capacity": capacity,
            "floor": floor,
            "bed_type": bed_type,
            "status": status,
            "amenities": [a.strip() for a in amenities.split(",") if a.strip()],
            "image": image,
            "description": description
        }, None

    except Exception as e:
        return False, None, str(e)


def update_room(room_id, room_data):
    """Updates an existing room's details (including base_price & demand_score) in MySQL."""
    try:
        number = str(room_data.get("number", "")).strip()
        room_type = str(room_data.get("type", "")).strip()
        base_price = float(room_data.get("base_price") or room_data.get("price") or 0)
        demand_score = float(room_data.get("demand_score") or 1.0)
        demand_score = max(0.5, min(2.5, demand_score))
        capacity = int(room_data.get("capacity", 2))
        floor = str(room_data.get("floor", "Floor 1")).strip()
        status = str(room_data.get("status", "Available")).strip()
        bed_type = str(room_data.get("bed_type") or room_data.get("bedType") or "Double Bed").strip()
        amenities = room_data.get("amenities", "")
        if isinstance(amenities, list):
            amenities = ", ".join(amenities)
        image = str(room_data.get("image", "")).strip() or "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=800&q=80"
        description = str(room_data.get("description", "")).strip()

        if not number or not room_type or base_price <= 0:
            return False, "Room Number, Type, and valid Base Price are required."

        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        cursor.execute(f"SELECT id FROM rooms WHERE number = {ph} AND id != {ph};", (number, int(room_id)))
        if cursor.fetchone():
            conn.close()
            return False, f"Room Number {number} is already assigned to another room."

        sql = f"""
            UPDATE rooms
            SET number = {ph}, type = {ph}, base_price = {ph}, demand_score = {ph},
                capacity = {ph}, floor = {ph}, bed_type = {ph}, status = {ph},
                amenities = {ph}, image = {ph}, description = {ph}
            WHERE id = {ph};
        """
        cursor.execute(sql, (
            number, room_type, base_price, demand_score,
            capacity, floor, bed_type, status,
            amenities, image, description, int(room_id)
        ))
        if is_sqlite:
            conn.commit()
        conn.close()
        return True, None
    except Exception as e:
        return False, str(e)


def delete_room(room_id):
    """Deletes a room from MySQL by ID."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"
        cursor.execute(f"DELETE FROM rooms WHERE id = {ph};", (int(room_id),))
        if is_sqlite:
            conn.commit()
        conn.close()
        return True, None
    except Exception as e:
        return False, str(e)


def update_room_status(number, status):
    """Updates operational status for a room directly in MySQL."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"
        cursor.execute(f"UPDATE rooms SET status = {ph} WHERE number = {ph};", (status, str(number)))
        if is_sqlite:
            conn.commit()
        conn.close()
        return True, None
    except Exception as e:
        return False, str(e)


def update_room_demand(room_id, demand_score, base_price=None):
    """Updates a room's AI demand_score (and optionally base_price) directly in MySQL."""
    try:
        d_score = max(0.5, min(2.5, round(float(demand_score), 2)))
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        if base_price is not None and float(base_price) > 0:
            cursor.execute(
                f"UPDATE rooms SET demand_score = {ph}, base_price = {ph} WHERE id = {ph};",
                (d_score, round(float(base_price), 2), int(room_id))
            )
        else:
            cursor.execute(
                f"UPDATE rooms SET demand_score = {ph} WHERE id = {ph};",
                (d_score, int(room_id))
            )
        if is_sqlite:
            conn.commit()
        conn.close()
        return True, None
    except Exception as e:
        return False, str(e)


def bulk_update_dynamic_prices(price_updates):
    """
    Persists ML-calculated dynamic prices (`current_price` and `price`) into MySQL.
    price_updates: list of (new_current_price, room_id) tuples.
    """
    if not price_updates:
        return True, None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        sql = f"UPDATE rooms SET current_price = {ph}, price = {ph} WHERE id = {ph};"
        for new_price, r_id in price_updates:
            cursor.execute(sql, (round(float(new_price), 2), round(float(new_price), 2), int(r_id)))

        if is_sqlite:
            conn.commit()
        conn.close()
        return True, None
    except Exception as e:
        return False, str(e)


# -----------------------------------------------------------------------------
# GUEST DIRECTORY QUERIES (LIVE MYSQL PROFILES + BOOKING AGGREGATION)
# -----------------------------------------------------------------------------

def fetch_guest_directory():
    """
    Fetches live guest profiles from MySQL `guests` table combined with
    live booking activity from `bookings` (including guests who booked directly).
    Returns (success: bool, payload: dict or None, error: str or None)
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # 1. Load registered guest profiles
        cursor.execute("SELECT id, name, email, phone, id_proof, vip_tier, created_at FROM guests ORDER BY id DESC;")
        guest_rows = [dict(r) for r in cursor.fetchall()]

        # 2. Load all booking records to compute live stay stats per guest
        cursor.execute("""
            SELECT id, booking_code, guest_name, guest_email, room_number,
                   preferred_room_type, check_in, check_out, total_amount, status, created_at
            FROM bookings
            ORDER BY id DESC;
        """)
        booking_rows = [dict(r) for r in cursor.fetchall()]
        conn.close()

        # Index profiles by normalized email
        guests_by_email = {}
        for g in guest_rows:
            email_key = str(g.get("email") or "").strip().lower()
            if not email_key:
                continue
            guests_by_email[email_key] = {
                "id": g.get("id"),
                "name": g.get("name") or "Guest",
                "email": email_key,
                "phone": g.get("phone") or "Not Provided",
                "id_proof": g.get("id_proof") or "Pending Verification",
                "vip_tier": g.get("vip_tier") or "Standard",
                "total_bookings": 0,
                "total_spend": 0.0,
                "latest_room": "--",
                "latest_check_in": "--",
                "latest_check_out": "--",
                "latest_booking_code": "--",
                "stay_status": "Registered",
                "created_at": str(g.get("created_at") or "")
            }

        # Merge live bookings into guest profiles (auto-adding booking-only guests)
        for b in booking_rows:
            email_key = str(b.get("guest_email") or "").strip().lower()
            if not email_key:
                continue
            if email_key not in guests_by_email:
                guests_by_email[email_key] = {
                    "id": f"BK-{b.get('id')}",
                    "name": b.get("guest_name") or "Guest",
                    "email": email_key,
                    "phone": "On File (Booking)",
                    "id_proof": "Check-in Verification",
                    "vip_tier": "Standard",
                    "total_bookings": 0,
                    "total_spend": 0.0,
                    "latest_room": "--",
                    "latest_check_in": "--",
                    "latest_check_out": "--",
                    "latest_booking_code": "--",
                    "stay_status": "Pending",
                    "created_at": str(b.get("created_at") or "")
                }

            profile = guests_by_email[email_key]
            profile["total_bookings"] += 1
            profile["total_spend"] = round(profile["total_spend"] + float(b.get("total_amount") or 0), 2)

            # First booking encountered is latest because bookings are ordered DESC
            if profile["latest_booking_code"] == "--":
                room_num = b.get("room_number")
                pref = b.get("preferred_room_type")
                profile["latest_room"] = f"Room {room_num}" if room_num else (f"Req: {pref}" if pref else "Unassigned")
                profile["latest_check_in"] = str(b.get("check_in") or "--")
                profile["latest_check_out"] = str(b.get("check_out") or "--")
                profile["latest_booking_code"] = b.get("booking_code") or f"BK-{b.get('id')}"
                profile["stay_status"] = b.get("status") or "Confirmed"

        guest_list = sorted(
            guests_by_email.values(),
            key=lambda x: (x["stay_status"] == "Checked-In", x["total_spend"]),
            reverse=True
        )

        total_guests = len(guest_list)
        in_house = sum(1 for g in guest_list if g["stay_status"] == "Checked-In")
        upcoming = sum(1 for g in guest_list if g["stay_status"] in ("Confirmed", "Reserved", "Pending"))
        vip_count = sum(1 for g in guest_list if "VIP" in g["vip_tier"] or "Gold" in g["vip_tier"])
        total_guest_spend = round(sum(g["total_spend"] for g in guest_list), 2)

        return True, {
            "summary": {
                "total_guests": total_guests,
                "in_house_guests": in_house,
                "upcoming_guests": upcoming,
                "vip_guests": vip_count,
                "total_guest_spend": total_guest_spend,
                "total_guest_spend_formatted": f"₹{int(total_guest_spend):,}"
            },
            "guests": guest_list,
            "last_synced": datetime.now().strftime("%d %b %Y, %I:%M:%S %p")
        }, None
    except Exception as e:
        return False, None, str(e)


def insert_guest(guest_data):
    """Registers a new guest profile directly into MySQL `guests` table."""
    try:
        name = str(guest_data.get("name", "")).strip()
        email = str(guest_data.get("email", "")).strip().lower()
        phone = str(guest_data.get("phone", "")).strip() or "Not Provided"
        id_proof = str(guest_data.get("id_proof", "")).strip() or "Pending Verification"
        vip_tier = str(guest_data.get("vip_tier", "Standard")).strip() or "Standard"

        if not name or not email:
            return False, None, "Guest Name and Email Address are required."

        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        cursor.execute(f"SELECT id FROM guests WHERE email = {ph};", (email,))
        if cursor.fetchone():
            conn.close()
            return False, None, f"A guest with email '{email}' already exists in the directory."

        cursor.execute(
            f"INSERT INTO guests (name, email, phone, id_proof, vip_tier) VALUES ({ph}, {ph}, {ph}, {ph}, {ph});",
            (name, email, phone, id_proof, vip_tier)
        )
        if is_sqlite:
            conn.commit()
        guest_id = cursor.lastrowid
        conn.close()

        return True, {
            "id": guest_id,
            "name": name,
            "email": email,
            "phone": phone,
            "id_proof": id_proof,
            "vip_tier": vip_tier
        }, None
    except Exception as e:
        return False, None, str(e)


# -----------------------------------------------------------------------------
# ANALYTICS & REPORTS QUERIES (LIVE MYSQL PERFORMANCE METRICS)
# -----------------------------------------------------------------------------

def fetch_analytics_report():
    """
    Computes live executive hotel analytics directly from MySQL (`rooms`, `bookings`, `payments`):
    - Occupancy rates, ADR, RevPAR, Total Revenue, Avg Booking Value
    - Monthly booking & revenue trends
    - Revenue breakdown by payment method
    - Room category performance & occupancy
    - Check-in / Check-out operational summary
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        curdate_expr = "date('now')" if is_sqlite else "CURDATE()"

        # 1. Room Inventory & Pricing Metrics
        cursor.execute("SELECT * FROM rooms ORDER BY number ASC;")
        rooms = [_normalize_room_row(r) for r in cursor.fetchall()]

        total_rooms = len(rooms)
        occupied_rooms = sum(1 for r in rooms if r["status"] == "Occupied")
        reserved_rooms = sum(1 for r in rooms if r["status"] == "Reserved")
        available_rooms = sum(1 for r in rooms if r["status"] == "Available")
        maintenance_rooms = sum(1 for r in rooms if r["status"] == "Maintenance")

        safe_total = total_rooms if total_rooms > 0 else 1
        occupancy_rate = round((occupied_rooms / safe_total) * 100.0, 1)
        effective_occupancy_rate = round(((occupied_rooms + reserved_rooms) / safe_total) * 100.0, 1)

        adr = round(sum(r["current_price"] for r in rooms) / safe_total, 2) if total_rooms > 0 else 0.0
        revpar = round(adr * (occupancy_rate / 100.0), 2)

        # Room Category Performance Breakdown
        cat_map = {}
        for r in rooms:
            t = r["type"]
            if t not in cat_map:
                cat_map[t] = {
                    "type": t, "total": 0, "occupied": 0, "available": 0,
                    "reserved": 0, "base_sum": 0.0, "dynamic_sum": 0.0
                }
            c = cat_map[t]
            c["total"] += 1
            if r["status"] == "Occupied":
                c["occupied"] += 1
            elif r["status"] == "Available":
                c["available"] += 1
            elif r["status"] == "Reserved":
                c["reserved"] += 1
            c["base_sum"] += r["base_price"]
            c["dynamic_sum"] += r["current_price"]

        category_performance = []
        for t, c in sorted(cat_map.items(), key=lambda kv: kv[1]["base_sum"] / max(kv[1]["total"], 1)):
            cnt = max(c["total"], 1)
            avg_base = round(c["base_sum"] / cnt, 2)
            avg_dyn = round(c["dynamic_sum"] / cnt, 2)
            occ_pct = round((c["occupied"] / cnt) * 100.0, 1)
            category_performance.append({
                "type": t,
                "total_rooms": c["total"],
                "occupied_rooms": c["occupied"],
                "available_rooms": c["available"],
                "reserved_rooms": c["reserved"],
                "occupancy_pct": occ_pct,
                "avg_base_price": avg_base,
                "avg_dynamic_price": avg_dyn,
                "daily_revenue_potential": round(c["dynamic_sum"], 2)
            })

        # 2. Bookings & Check-in / Check-out Summary
        cursor.execute("""
            SELECT id, booking_code, guest_name, guest_email, room_number,
                   preferred_room_type, check_in, check_out, total_amount, status, created_at
            FROM bookings
            ORDER BY check_in DESC, id DESC;
        """)
        bookings = [dict(r) for r in cursor.fetchall()]

        total_bookings = len(bookings)
        checked_in_count = sum(1 for b in bookings if b.get("status") == "Checked-In")
        checked_out_count = sum(1 for b in bookings if b.get("status") == "Checked-Out")
        confirmed_count = sum(1 for b in bookings if b.get("status") == "Confirmed")
        reserved_bk_count = sum(1 for b in bookings if b.get("status") == "Reserved")
        pending_count = sum(1 for b in bookings if b.get("status") == "Pending")
        cancelled_count = sum(1 for b in bookings if b.get("status") == "Cancelled")

        cursor.execute(f"SELECT COUNT(*) AS cnt FROM bookings WHERE DATE(check_in) = {curdate_expr} AND status != 'Cancelled';")
        r_in = cursor.fetchone()
        today_checkins = int(r_in["cnt"] if isinstance(r_in, dict) else r_in[0])

        cursor.execute(f"SELECT COUNT(*) AS cnt FROM bookings WHERE DATE(check_out) = {curdate_expr} AND status != 'Cancelled';")
        r_out = cursor.fetchone()
        today_checkouts = int(r_out["cnt"] if isinstance(r_out, dict) else r_out[0])

        # 3. Payments & Revenue Breakdown
        cursor.execute("SELECT id, booking_id, amount, payment_method, payment_status, payment_date FROM payments;")
        payments = [dict(r) for r in cursor.fetchall()]
        conn.close()

        completed_payments = [p for p in payments if str(p.get("payment_status") or "").upper() in ("COMPLETED", "SUCCESS", "PAID")]
        total_revenue = round(sum(float(p.get("amount") or 0) for p in completed_payments), 2)
        avg_booking_value = round(
            sum(float(b.get("total_amount") or 0) for b in bookings) / max(total_bookings, 1), 2
        )

        # Payment Method Breakdown
        pm_totals = {}
        for p in completed_payments:
            method = p.get("payment_method") or "Other"
            pm_totals[method] = round(pm_totals.get(method, 0.0) + float(p.get("amount") or 0), 2)

        payment_methods = {
            "labels": list(pm_totals.keys()) if pm_totals else ["No Completed Payments"],
            "amounts": list(pm_totals.values()) if pm_totals else [0]
        }

        # Monthly Booking & Revenue Trends (group live bookings by YYYY-MM)
        monthly_map = {}
        for b in bookings:
            dt_raw = b.get("check_in") or b.get("created_at")
            if not dt_raw:
                continue
            dt_str = str(dt_raw)[:7]  # YYYY-MM
            if dt_str not in monthly_map:
                monthly_map[dt_str] = {"bookings": 0, "revenue": 0.0, "checkins": 0}
            monthly_map[dt_str]["bookings"] += 1
            monthly_map[dt_str]["revenue"] = round(monthly_map[dt_str]["revenue"] + float(b.get("total_amount") or 0), 2)
            if b.get("status") in ("Checked-In", "Checked-Out"):
                monthly_map[dt_str]["checkins"] += 1

        sorted_months = sorted(monthly_map.keys())
        month_labels = []
        month_bookings = []
        month_revenue = []
        for ym in sorted_months:
            try:
                label = datetime.strptime(ym, "%Y-%m").strftime("%b %Y")
            except Exception:
                label = ym
            month_labels.append(label)
            month_bookings.append(monthly_map[ym]["bookings"])
            month_revenue.append(monthly_map[ym]["revenue"])

        # Format check-in / check-out log
        checkin_checkout_log = []
        for b in bookings[:15]:
            room_num = b.get("room_number")
            pref = b.get("preferred_room_type")
            checkin_checkout_log.append({
                "booking_code": b.get("booking_code") or f"BK-{b.get('id')}",
                "guest_name": b.get("guest_name") or "Guest",
                "guest_email": b.get("guest_email") or "",
                "room": f"Room {room_num}" if room_num else (f"Req: {pref}" if pref else "Unassigned"),
                "check_in": str(b.get("check_in") or "--"),
                "check_out": str(b.get("check_out") or "--"),
                "amount": float(b.get("total_amount") or 0),
                "status": b.get("status") or "Confirmed"
            })

        return True, {
            "kpis": {
                "total_rooms": total_rooms,
                "occupied_rooms": occupied_rooms,
                "available_rooms": available_rooms,
                "reserved_rooms": reserved_rooms,
                "maintenance_rooms": maintenance_rooms,
                "occupancy_rate_pct": occupancy_rate,
                "effective_occupancy_pct": effective_occupancy_rate,
                "total_revenue": total_revenue,
                "total_revenue_formatted": f"₹{int(total_revenue):,}",
                "adr": adr,
                "adr_formatted": f"₹{int(round(adr)):,}",
                "revpar": revpar,
                "revpar_formatted": f"₹{int(round(revpar)):,}",
                "avg_booking_value": avg_booking_value,
                "avg_booking_value_formatted": f"₹{int(round(avg_booking_value)):,}",
                "total_bookings": total_bookings,
                "today_checkins": today_checkins,
                "today_checkouts": today_checkouts,
                "completed_payments_count": len(completed_payments)
            },
            "booking_status_summary": {
                "Checked-In": checked_in_count,
                "Confirmed": confirmed_count,
                "Reserved": reserved_bk_count,
                "Checked-Out": checked_out_count,
                "Pending": pending_count,
                "Cancelled": cancelled_count
            },
            "monthly_trends": {
                "labels": month_labels,
                "bookings": month_bookings,
                "revenue": month_revenue
            },
            "payment_methods": payment_methods,
            "category_performance": category_performance,
            "checkin_checkout_log": checkin_checkout_log,
            "generated_at": datetime.now().strftime("%d %b %Y, %I:%M:%S %p")
        }, None
    except Exception as e:
        return False, None, str(e)


# -----------------------------------------------------------------------------
# MODULE 1: AI HOTEL CHATBOT QUERIES (`faq_knowledge_base` & `chatbot_logs`)
# -----------------------------------------------------------------------------

def fetch_chatbot_faqs():
    """Fetches all FAQ knowledge base entries from MySQL."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, category, keywords, question, answer FROM faq_knowledge_base ORDER BY id ASC;")
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return True, rows, None
    except Exception as e:
        return False, [], str(e)


def log_chatbot_interaction(session_id, user_query, bot_reply, matched_category="General"):
    """Persists each guest chatbot Q&A turn into MySQL `chatbot_logs`."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"
        cursor.execute(
            f"INSERT INTO chatbot_logs (session_id, user_query, bot_reply, matched_category) VALUES ({ph}, {ph}, {ph}, {ph});",
            (session_id or "guest-web", str(user_query)[:1000], str(bot_reply)[:2000], str(matched_category)[:50])
        )
        if is_sqlite:
            conn.commit()
        conn.close()
        return True, None
    except Exception as e:
        return False, str(e)


def fetch_chatbot_recent_logs(limit=15):
    """Fetches recent chatbot conversation logs from MySQL."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(f"SELECT id, session_id, user_query, bot_reply, matched_category, created_at FROM chatbot_logs ORDER BY id DESC LIMIT {int(limit)};")
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        for r in rows:
            r["created_at"] = str(r.get("created_at") or "")
        return True, rows, None
    except Exception as e:
        return False, [], str(e)


# -----------------------------------------------------------------------------
# MODULE 2: SMART HOUSEKEEPING QUERIES (`housekeeping_tasks` <-> `rooms` SYNC)
# -----------------------------------------------------------------------------

def fetch_housekeeping_overview():
    """
    Fetches all live housekeeping tasks joined with MySQL `rooms` inventory,
    plus summary KPIs and room options for new task assignments.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                h.task_id,
                h.room_id,
                r.number AS room_number,
                r.type AS room_type,
                r.floor AS room_floor,
                r.status AS room_status,
                h.assigned_staff,
                h.priority,
                h.status,
                h.notes,
                h.updated_at
            FROM housekeeping_tasks h
            INNER JOIN rooms r ON h.room_id = r.id
            ORDER BY
                CASE h.status
                    WHEN 'Pending' THEN 1
                    WHEN 'In Progress' THEN 2
                    ELSE 3
                END,
                CASE h.priority
                    WHEN 'Urgent' THEN 1
                    WHEN 'High' THEN 2
                    WHEN 'Medium' THEN 3
                    ELSE 4
                END,
                h.updated_at DESC;
        """)
        task_rows = [dict(r) for r in cursor.fetchall()]

        cursor.execute("SELECT id, number, type, floor, status FROM rooms ORDER BY number ASC;")
        room_rows = [dict(r) for r in cursor.fetchall()]
        conn.close()

        tasks = []
        for t in task_rows:
            tasks.append({
                "task_id": int(t["task_id"]),
                "room_id": int(t["room_id"]),
                "room_number": str(t["room_number"]),
                "room_type": t["room_type"],
                "room_floor": t["room_floor"],
                "room_status": t["room_status"],
                "assigned_staff": t["assigned_staff"],
                "priority": t["priority"],
                "status": t["status"],
                "notes": t.get("notes") or "",
                "updated_at": str(t.get("updated_at") or "")[:19]
            })

        summary = {
            "total_tasks": len(tasks),
            "pending_count": sum(1 for t in tasks if t["status"] == "Pending"),
            "in_progress_count": sum(1 for t in tasks if t["status"] == "In Progress"),
            "cleaned_count": sum(1 for t in tasks if t["status"] == "Cleaned & Prepped"),
            "urgent_count": sum(1 for t in tasks if t["priority"] in ("Urgent", "High") and t["status"] != "Cleaned & Prepped")
        }

        return True, {
            "summary": summary,
            "tasks": tasks,
            "rooms": room_rows,
            "last_synced": datetime.now().strftime("%d %b %Y, %I:%M:%S %p")
        }, None
    except Exception as e:
        return False, None, str(e)


def assign_housekeeping_task(room_id, assigned_staff, priority="Medium", status="Pending", notes=""):
    """
    Creates a new housekeeping cleaning task in MySQL `housekeeping_tasks`.
    If initial status is 'Cleaned & Prepped', automatically updates `rooms.status = 'Available'`.
    """
    try:
        rid = int(room_id)
        staff = str(assigned_staff or "").strip()
        prio = str(priority or "Medium").strip()
        st = str(status or "Pending").strip()
        note = str(notes or "").strip()

        if not staff:
            return False, None, "Assigned staff member name is required."
        if prio not in ("Low", "Medium", "High", "Urgent"):
            prio = "Medium"
        if st not in ("Pending", "In Progress", "Cleaned & Prepped"):
            st = "Pending"

        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        cursor.execute(f"SELECT id, number, status FROM rooms WHERE id = {ph};", (rid,))
        room = cursor.fetchone()
        if not room:
            conn.close()
            return False, None, "Selected room does not exist in MySQL."

        room_num = str(room["number"] if isinstance(room, dict) else room[1])

        cursor.execute(
            f"INSERT INTO housekeeping_tasks (room_id, assigned_staff, priority, status, notes) VALUES ({ph}, {ph}, {ph}, {ph}, {ph});",
            (rid, staff, prio, st, note)
        )
        task_id = cursor.lastrowid

        room_synced = False
        if st == "Cleaned & Prepped":
            cursor.execute(f"UPDATE rooms SET status = 'Available' WHERE id = {ph};", (rid,))
            room_synced = True

        if is_sqlite:
            conn.commit()
        conn.close()

        return True, {
            "task_id": task_id,
            "room_id": rid,
            "room_number": room_num,
            "assigned_staff": staff,
            "priority": prio,
            "status": st,
            "notes": note,
            "room_marked_available": room_synced
        }, None
    except Exception as e:
        return False, None, str(e)


def update_housekeeping_status(task_id, new_status, assigned_staff=None, priority=None):
    """
    Updates a housekeeping task's status in MySQL `housekeeping_tasks`.
    CRITICAL INVENTORY SYNC:
    When `new_status == 'Cleaned & Prepped'`, automatically updates the linked room in
    `rooms` to status = 'Available' so it is immediately bookable across the entire ERP!
    """
    try:
        tid = int(task_id)
        st = str(new_status or "").strip()
        if st not in ("Pending", "In Progress", "Cleaned & Prepped"):
            return False, None, "Status must be 'Pending', 'In Progress', or 'Cleaned & Prepped'."

        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        cursor.execute(f"""
            SELECT h.task_id, h.room_id, r.number AS room_number, h.assigned_staff, h.priority
            FROM housekeeping_tasks h
            INNER JOIN rooms r ON h.room_id = r.id
            WHERE h.task_id = {ph};
        """, (tid,))
        existing = cursor.fetchone()
        if not existing:
            conn.close()
            return False, None, f"Housekeeping task #{tid} not found."

        ex_dict = dict(existing)
        rid = int(ex_dict["room_id"])
        room_num = str(ex_dict["room_number"])
        staff_val = str(assigned_staff).strip() if assigned_staff else ex_dict["assigned_staff"]
        prio_val = str(priority).strip() if priority in ("Low", "Medium", "High", "Urgent") else ex_dict["priority"]

        now_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute(
            f"UPDATE housekeeping_tasks SET status = {ph}, assigned_staff = {ph}, priority = {ph}, updated_at = {ph} WHERE task_id = {ph};",
            (st, staff_val, prio_val, now_ts, tid)
        )

        # Sync directly with `rooms` inventory table when marked Cleaned & Prepped
        room_synced_available = False
        if st == "Cleaned & Prepped":
            cursor.execute(f"UPDATE rooms SET status = 'Available' WHERE id = {ph};", (rid,))
            room_synced_available = True

        if is_sqlite:
            conn.commit()
        conn.close()

        return True, {
            "task_id": tid,
            "room_id": rid,
            "room_number": room_num,
            "status": st,
            "assigned_staff": staff_val,
            "priority": prio_val,
            "room_marked_available": room_synced_available,
            "updated_at": now_ts
        }, None
    except Exception as e:
        return False, None, str(e)


def delete_housekeeping_task(task_id):
    """Deletes a housekeeping task by task_id from MySQL."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"
        cursor.execute(f"DELETE FROM housekeeping_tasks WHERE task_id = {ph};", (int(task_id),))
        if is_sqlite:
            conn.commit()
        conn.close()
        return True, None
    except Exception as e:
        return False, str(e)


# =============================================================================
# MODULE: DIGITAL ROOM KEY & SMART DOOR UNLOCK SYSTEM
# =============================================================================

def update_room_door_state(room_id, door_status, auto_lock_at=None):
    """
    Updates the physical/simulated door status of a room ('LOCKED' or 'UNLOCKED').
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        auto_lock_val = auto_lock_at.strftime("%Y-%m-%d %H:%M:%S") if auto_lock_at else None

        cursor.execute(
            f"UPDATE room_door_status SET door_status = {ph}, auto_lock_at = {ph} WHERE room_id = {ph};",
            (door_status, auto_lock_val, int(room_id))
        )
        if is_sqlite:
            conn.commit()
        conn.close()
        return True, None
    except Exception as e:
        return False, str(e)


def get_room_door_status_by_id(room_id):
    """
    Retrieves current door status, automatically relocking if auto_lock_at has passed.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        cursor.execute(
            f"SELECT door_status, auto_lock_at FROM room_door_status WHERE room_id = {ph} LIMIT 1;",
            (int(room_id),)
        )
        row = cursor.fetchone()
        if not row:
            conn.close()
            return "LOCKED", None

        data = dict(row)
        st = data.get("door_status", "LOCKED")
        auto_lock = data.get("auto_lock_at")

        if auto_lock and isinstance(auto_lock, str):
            try:
                auto_lock = datetime.strptime(auto_lock, "%Y-%m-%d %H:%M:%S")
            except Exception:
                auto_lock = None

        # Check auto-relock
        if st == "UNLOCKED" and auto_lock and datetime.now() >= auto_lock:
            cursor.execute(
                f"UPDATE room_door_status SET door_status = 'LOCKED', auto_lock_at = NULL WHERE room_id = {ph};",
                (int(room_id),)
            )
            if is_sqlite:
                conn.commit()
            st = "LOCKED"
            auto_lock = None

        conn.close()
        return st, auto_lock
    except Exception:
        return "LOCKED", None


def get_room_door_status_by_number(room_number):
    """Retrieves current door status by room number."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        cursor.execute(
            f"SELECT r.id, r.number, s.door_status, s.auto_lock_at "
            f"FROM rooms r "
            f"LEFT JOIN room_door_status s ON r.id = s.room_id "
            f"WHERE r.number = {ph} LIMIT 1;",
            (str(room_number).strip(),)
        )
        row = cursor.fetchone()
        if not row:
            conn.close()
            return "LOCKED", None

        data = dict(row)
        room_id = data["id"]
        conn.close()
        return get_room_door_status_by_id(room_id)
    except Exception:
        return "LOCKED", None


def create_or_get_digital_key(booking_id):
    """
    Generates or retrieves a unique digital room key for a checked-in booking.
    Strict Rule: Only guests in 'Checked-In' status can receive an active digital key.
    Returns (success: bool, key_data: dict, error: str or None).
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        # 1. Fetch booking & room details
        cursor.execute(
            f"SELECT b.id, b.booking_code, b.guest_name, b.guest_email, g.id AS guest_id, b.room_number, "
            f"       b.check_in, b.check_out, b.status AS booking_status, "
            f"       r.id AS room_id, r.type AS room_type "
            f"FROM bookings b "
            f"LEFT JOIN rooms r ON b.room_number = r.number "
            f"LEFT JOIN guests g ON b.guest_email = g.email "
            f"WHERE b.id = {ph} LIMIT 1;",
            (int(booking_id),)
        )
        row = cursor.fetchone()
        if not row:
            conn.close()
            return False, None, f"Booking #{booking_id} not found."

        b = dict(row)
        b_status = b.get("booking_status")

        # 2. Strict Check-in Validation
        if b_status != "Checked-In":
            conn.close()
            if b_status in ("Confirmed", "Reserved", "Pending"):
                return False, None, "Digital Key cannot be generated before guest check-in. Please complete check-in first."
            elif b_status == "Checked-Out":
                return False, None, "Digital Key cannot be generated for checked-out reservations."
            else:
                return False, None, f"Booking status is '{b_status}'. Active check-in is required to access digital room keys."

        room_id = b.get("room_id")
        if not room_id:
            conn.close()
            return False, None, f"No room currently allocated for Booking #{b.get('booking_code')}."

        now = datetime.now()
        now_str = now.strftime("%Y-%m-%d %H:%M:%S")

        # 3. Check for existing active unexpired key
        cursor.execute(
            f"SELECT id, guest_id, booking_id, room_id, token_hash, raw_key_preview, "
            f"       activation_time, expiry_time, status, created_at "
            f"FROM digital_room_keys "
            f"WHERE booking_id = {ph} AND status = 'active' "
            f"ORDER BY id DESC LIMIT 1;",
            (int(booking_id),)
        )
        existing_key = cursor.fetchone()
        if existing_key:
            k = dict(existing_key)
            exp = k["expiry_time"]
            if isinstance(exp, str):
                try:
                    exp = datetime.strptime(exp, "%Y-%m-%d %H:%M:%S")
                except Exception:
                    exp = None

            # If not expired, reuse
            if not exp or exp > now:
                conn.close()
                return True, {
                    "key_id": k["id"],
                    "booking_id": int(booking_id),
                    "booking_code": b["booking_code"],
                    "guest_name": b["guest_name"],
                    "guest_email": b["guest_email"],
                    "room_number": b["room_number"],
                    "room_type": b["room_type"],
                    "token_hash": k["token_hash"],
                    "raw_key_preview": k["raw_key_preview"],
                    "activation_time": str(k["activation_time"]),
                    "expiry_time": str(k["expiry_time"]),
                    "status": "active",
                    "is_new": False
                }, None
            else:
                # Mark old key as expired
                cursor.execute(f"UPDATE digital_room_keys SET status = 'expired' WHERE id = {ph};", (k["id"],))

        # 4. Generate new secure digital key
        raw_token = secrets.token_hex(24)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        key_preview = f"SG-{b['room_number']}-{secrets.token_hex(3).upper()}"

        # Calculate expiry: check_out date + 14 hours (e.g. 2:00 PM on checkout day)
        check_out_date = b.get("check_out")
        if isinstance(check_out_date, str):
            try:
                check_out_date = datetime.strptime(check_out_date, "%Y-%m-%d").date()
            except Exception:
                check_out_date = (now + timedelta(days=1)).date()
        elif isinstance(check_out_date, datetime):
            check_out_date = check_out_date.date()

        expiry_dt = datetime.combine(check_out_date, datetime.min.time()) + timedelta(hours=14)
        if expiry_dt <= now:
            expiry_dt = now + timedelta(hours=24)
        expiry_str = expiry_dt.strftime("%Y-%m-%d %H:%M:%S")

        guest_id = b.get("guest_id")

        cursor.execute(
            f"INSERT INTO digital_room_keys "
            f"(guest_id, booking_id, room_id, token_hash, raw_key_preview, activation_time, expiry_time, status) "
            f"VALUES ({ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, 'active');",
            (guest_id, int(booking_id), room_id, token_hash, key_preview, now_str, expiry_str)
        )
        if is_sqlite:
            new_id = cursor.lastrowid
            conn.commit()
        else:
            new_id = cursor.lastrowid

        conn.close()

        return True, {
            "key_id": new_id,
            "booking_id": int(booking_id),
            "booking_code": b["booking_code"],
            "guest_name": b["guest_name"],
            "guest_email": b["guest_email"],
            "room_number": b["room_number"],
            "room_type": b["room_type"],
            "token_hash": token_hash,
            "raw_key_preview": key_preview,
            "activation_time": now_str,
            "expiry_time": expiry_str,
            "status": "active",
            "is_new": True
        }, None
    except Exception as e:
        return False, None, str(e)


def validate_and_unlock_door(booking_id, room_number_attempt, access_method="Mobile Dashboard"):
    """
    Validates guest authorization and simulates unlocking the assigned room door.
    Strict backend verification rules:
    1. Booking must exist and have status 'Checked-In'.
    2. Digital key must exist, be 'active', and not expired.
    3. Room number must strictly match the guest's assigned room.
    4. Records every access event (Granted or Denied) in MySQL `door_access_logs`.
    Returns (success: bool, data: dict, error: str or None).
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        now = datetime.now()
        now_str = now.strftime("%Y-%m-%d %H:%M:%S")

        # 1. Fetch booking, room, and guest details
        cursor.execute(
            f"SELECT b.id AS booking_id, b.booking_code, b.guest_name, b.guest_email, g.id AS guest_id, "
            f"       b.room_number, b.status AS booking_status, "
            f"       r.id AS room_id, r.type AS room_type "
            f"FROM bookings b "
            f"LEFT JOIN rooms r ON b.room_number = r.number "
            f"LEFT JOIN guests g ON b.guest_email = g.email "
            f"WHERE b.id = {ph} LIMIT 1;",
            (int(booking_id),)
        )
        b_row = cursor.fetchone()
        if not b_row:
            conn.close()
            return False, None, "Access Denied: Booking record not found."

        b = dict(b_row)
        guest_id = b.get("guest_id")
        room_id = b.get("room_id")
        assigned_room = str(b.get("room_number") or "").strip()

        # Helper to log denied attempt
        def _log_denial(reason):
            cursor.execute(
                f"INSERT INTO door_access_logs (guest_id, booking_id, room_id, access_time, access_status, door_status, access_method, failure_reason) "
                f"VALUES ({ph}, {ph}, {ph}, {ph}, 'Denied', 'Locked', {ph}, {ph});",
                (guest_id, int(booking_id), room_id or 1, now_str, access_method, reason)
            )
            if is_sqlite:
                conn.commit()
            conn.close()

        # 2. Check Booking Status
        b_status = b.get("booking_status")
        if b_status != "Checked-In":
            reason = f"Access Denied: Booking status is '{b_status}'. Only currently checked-in guests can unlock doors."
            _log_denial(reason)
            return False, None, reason

        # 3. Check Assigned Room Match
        attempted_room = str(room_number_attempt or assigned_room).strip()
        if attempted_room != assigned_room:
            reason = f"Unauthorized Room Access: You are assigned Room {assigned_room}, but attempted to unlock Room {attempted_room}."
            _log_denial(reason)
            return False, None, reason

        # 4. Check Digital Key Status
        cursor.execute(
            f"SELECT id, status, expiry_time, raw_key_preview FROM digital_room_keys "
            f"WHERE booking_id = {ph} "
            f"ORDER BY id DESC LIMIT 1;",
            (int(booking_id),)
        )
        k_row = cursor.fetchone()
        if not k_row:
            reason = "Access Denied: No digital room key found for this booking. Please contact the front desk."
            _log_denial(reason)
            return False, None, reason

        k = dict(k_row)
        key_status = k.get("status")

        if key_status == "revoked":
            reason = "Access Denied: Your digital room key has been revoked by hotel management."
            _log_denial(reason)
            return False, None, reason

        exp = k.get("expiry_time")
        if isinstance(exp, str):
            try:
                exp = datetime.strptime(exp, "%Y-%m-%d %H:%M:%S")
            except Exception:
                exp = None

        if exp and now > exp:
            cursor.execute(f"UPDATE digital_room_keys SET status = 'expired' WHERE id = {ph};", (k["id"],))
            reason = f"Access Denied: Digital room key expired on {exp.strftime('%Y-%m-%d %H:%M:%S')}."
            _log_denial(reason)
            return False, None, reason

        # 5. ALL VALIDATIONS PASSED -> LOG GRANTED & UNLOCK DOOR
        cursor.execute(
            f"INSERT INTO door_access_logs (guest_id, booking_id, room_id, access_time, access_status, door_status, access_method) "
            f"VALUES ({ph}, {ph}, {ph}, {ph}, 'Granted', 'Unlocked', {ph});",
            (guest_id, int(booking_id), room_id, now_str, access_method)
        )
        if is_sqlite:
            conn.commit()
        conn.close()

        # Trigger Hardware Service Simulation (5 seconds pulse)
        from door_lock_service import get_door_service
        door_service = get_door_service()
        unlock_result = door_service.unlock_door(room_id, assigned_room, duration_seconds=5)

        return True, {
            "booking_id": int(booking_id),
            "guest_name": b["guest_name"],
            "room_number": assigned_room,
            "access_status": "Granted",
            "door_status": "UNLOCKED",
            "auto_relock_seconds": 5,
            "access_method": access_method,
            "hardware_mode": unlock_result.get("mode", "SIMULATED UNLOCK"),
            "message": f"Access Granted! Room {assigned_room} door is UNLOCKED (SIMULATED UNLOCK).",
            "unlocked_at": now_str
        }, None

    except Exception as e:
        return False, None, f"Door unlock system error: {str(e)}"


def get_guest_digital_key_data(booking_id_or_code, guest_email=None):
    """
    Retrieves complete dashboard payload for the Guest Digital Room Key page.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        # Search by booking_code or booking id
        if str(booking_id_or_code).isdigit():
            query_cond = f"b.id = {ph}"
            query_param = int(booking_id_or_code)
        else:
            query_cond = f"b.booking_code = {ph}"
            query_param = str(booking_id_or_code).strip()

        cursor.execute(
            f"SELECT b.id AS booking_id, b.booking_code, b.guest_name, b.guest_email, g.id AS guest_id, "
            f"       b.room_number, b.check_in, b.check_out, b.status AS booking_status, "
            f"       r.id AS room_id, r.type AS room_type "
            f"FROM bookings b "
            f"LEFT JOIN rooms r ON b.room_number = r.number "
            f"LEFT JOIN guests g ON b.guest_email = g.email "
            f"WHERE {query_cond} LIMIT 1;",
            (query_param,)
        )
        row = cursor.fetchone()
        if not row:
            conn.close()
            return False, None, "Reservation not found."

        b = dict(row)

        # Email verification if provided
        if guest_email and b["guest_email"].strip().lower() != guest_email.strip().lower():
            conn.close()
            return False, None, "Email address does not match this reservation."

        booking_id = b["booking_id"]
        room_id = b["room_id"]
        room_number = b["room_number"]

        # Fetch or auto-create digital key if checked-in
        if b["booking_status"] == "Checked-In":
            conn.close()
            create_or_get_digital_key(booking_id)
            conn = get_db_connection()
            cursor = conn.cursor()

        # Fetch latest digital key
        cursor.execute(
            f"SELECT id, token_hash, raw_key_preview, activation_time, expiry_time, status "
            f"FROM digital_room_keys WHERE booking_id = {ph} ORDER BY id DESC LIMIT 1;",
            (booking_id,)
        )
        k_row = cursor.fetchone()
        k = dict(k_row) if k_row else None

        # Fetch door status with auto-relock evaluation
        door_status, auto_lock_at = get_room_door_status_by_id(room_id) if room_id else ("LOCKED", None)

        # Fetch recent 5 access logs for this booking
        cursor.execute(
            f"SELECT id, access_time, access_status, door_status, access_method, failure_reason "
            f"FROM door_access_logs WHERE booking_id = {ph} ORDER BY id DESC LIMIT 5;",
            (booking_id,)
        )
        logs = [dict(log) for log in cursor.fetchall()]
        conn.close()

        return True, {
            "booking": {
                "id": booking_id,
                "code": b["booking_code"],
                "guest_name": b["guest_name"],
                "guest_email": b["guest_email"],
                "room_number": room_number,
                "room_type": b["room_type"],
                "check_in": str(b["check_in"]),
                "check_out": str(b["check_out"]),
                "status": b["booking_status"]
            },
            "digital_key": {
                "preview": k.get("raw_key_preview") if k else "NO-KEY",
                "token_hash": k.get("token_hash") if k else "",
                "status": k.get("status") if k else "pending",
                "activation_time": str(k.get("activation_time")) if k else "Pending Check-in",
                "expiry_time": str(k.get("expiry_time")) if k else "Pending Check-in",
                "is_active": (k.get("status") == "active") if k else False
            },
            "door": {
                "status": door_status,
                "auto_lock_at": str(auto_lock_at) if auto_lock_at else None
            },
            "recent_logs": logs
        }, None

    except Exception as e:
        return False, None, str(e)


def fetch_admin_digital_keys_overview():
    """
    Fetches full KPI metrics, digital keys list, access logs, and all rooms' door status.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)

        now = datetime.now()

        # 1. KPI Counts
        cursor.execute("""
            SELECT 
                COUNT(*) AS total_keys,
                SUM(CASE WHEN status = 'active' THEN 1 ELSE 0 END) AS active_keys,
                SUM(CASE WHEN status = 'revoked' THEN 1 ELSE 0 END) AS revoked_keys,
                SUM(CASE WHEN status = 'expired' THEN 1 ELSE 0 END) AS expired_keys
            FROM digital_room_keys;
        """)
        k_row = cursor.fetchone()
        k_dict = dict(k_row) if k_row else {}

        cursor.execute("""
            SELECT 
                COUNT(*) AS total_attempts,
                SUM(CASE WHEN access_status = 'Granted' THEN 1 ELSE 0 END) AS granted_attempts,
                SUM(CASE WHEN access_status = 'Denied' THEN 1 ELSE 0 END) AS denied_attempts
            FROM door_access_logs;
        """)
        a_row = cursor.fetchone()
        a_dict = dict(a_row) if a_row else {}

        stats = {
            "total_keys": k_dict.get("total_keys") or 0,
            "active_keys": k_dict.get("active_keys") or 0,
            "expired_keys": k_dict.get("expired_keys") or 0,
            "revoked_keys": k_dict.get("revoked_keys") or 0,
            "total_attempts": a_dict.get("total_attempts") or 0,
            "granted_attempts": a_dict.get("granted_attempts") or 0,
            "denied_attempts": a_dict.get("denied_attempts") or 0
        }

        # 2. Detailed Keys Table
        cursor.execute("""
            SELECT k.id, k.booking_id, k.room_id, k.token_hash, k.raw_key_preview,
                   k.activation_time, k.expiry_time, k.status, k.created_at,
                   b.booking_code, b.guest_name, b.guest_email, b.room_number, b.status AS booking_status,
                   r.type AS room_type, s.door_status
            FROM digital_room_keys k
            JOIN bookings b ON k.booking_id = b.id
            LEFT JOIN rooms r ON k.room_id = r.id
            LEFT JOIN room_door_status s ON r.id = s.room_id
            ORDER BY k.id DESC LIMIT 100;
        """)
        keys = [dict(r) for r in cursor.fetchall()]

        # 3. Recent Door Access Logs
        cursor.execute("""
            SELECT l.id, l.access_time, l.access_status, l.door_status, l.access_method, l.failure_reason,
                   b.booking_code, b.guest_name, r.number AS room_number
            FROM door_access_logs l
            LEFT JOIN bookings b ON l.booking_id = b.id
            LEFT JOIN rooms r ON l.room_id = r.id
            ORDER BY l.id DESC LIMIT 50;
        """)
        logs = [dict(r) for r in cursor.fetchall()]

        # 4. Room Door Status Matrix (All 30 rooms)
        cursor.execute("""
            SELECT r.id, r.number, r.type, r.status AS room_status,
                   COALESCE(s.door_status, 'LOCKED') AS door_status,
                   s.last_updated, s.auto_lock_at
            FROM rooms r
            LEFT JOIN room_door_status s ON r.id = s.room_id
            ORDER BY CAST(r.number AS UNSIGNED) ASC;
        """)
        doors = [dict(r) for r in cursor.fetchall()]

        # 5. Checked-in Bookings ready for Key Generation
        cursor.execute("""
            SELECT b.id, b.booking_code, b.guest_name, b.guest_email, b.room_number, b.check_in, b.check_out, b.status
            FROM bookings b
            WHERE b.status = 'Checked-In'
            ORDER BY b.id DESC LIMIT 30;
        """)
        eligible_bookings = [dict(r) for r in cursor.fetchall()]

        conn.close()
        return True, {
            "stats": stats,
            "keys": keys,
            "logs": logs,
            "doors": doors,
            "eligible_bookings": eligible_bookings
        }, None

    except Exception as e:
        return False, None, str(e)


def revoke_digital_key(key_id):
    """Revokes a digital room key immediately."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        is_sqlite = _is_sqlite_conn(conn)
        ph = "?" if is_sqlite else "%s"

        cursor.execute(f"UPDATE digital_room_keys SET status = 'revoked' WHERE id = {ph};", (int(key_id),))
        if is_sqlite:
            conn.commit()
        conn.close()
        return True, None
    except Exception as e:
        return False, str(e)


# =============================================================================
