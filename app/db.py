"""SQLite persistence and deterministic seed data for the KitDesk web application."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

DEFAULT_APP_DB_PATH = Path(
    os.environ.get(
        "KITDESK_DB_PATH",
        str(Path(__file__).resolve().parent / "kitdesk.db"),
    )
)

SEED_USERS = [
    ("student@kitdesk.edu", "Pass123!", "Muhammad Anas", "23F-3094", "student", 0),
    ("usman@kitdesk.edu", "Pass123!", "Usman Bajwa", "23F-3010", "student", 0),
    ("ta@kitdesk.edu", "TaPass123!", "Bilal Tariq", "21F-1102", "ta", 0),
    ("locked@kitdesk.edu", "Locked123!", "Saad Raza", "23F-3188", "student", 1),
]

SEED_ITEMS = [
    (
        "KD-MCU-01",
        "ESP32-S3 DevKit",
        "Microcontrollers",
        "Dual-core Wi-Fi and BLE board with USB-C cable and pinout card.",
        8,
        1500,
    ),
    (
        "KD-MCU-02",
        "Arduino Uno R4 Minima",
        "Microcontrollers",
        "32-bit Renesas RA4M1 board for introductory embedded labs.",
        5,
        1200,
    ),
    (
        "KD-MCU-03",
        "Raspberry Pi Pico W",
        "Microcontrollers",
        "RP2040 board with pre-soldered headers and wireless chip.",
        0,
        900,
    ),
    (
        "KD-SNS-01",
        "Ultrasonic & IR Sensor Pack",
        "Sensors",
        "HC-SR04 rangefinder, TCRT5000 line tracker, and 20 jumper wires.",
        10,
        600,
    ),
    (
        "KD-SNS-02",
        "BME280 Environment Module",
        "Sensors",
        "I2C temperature, humidity, and barometric pressure breakout.",
        6,
        850,
    ),
    (
        "KD-PRB-01",
        "8-Channel USB Logic Analyzer",
        "Probes & Power",
        "24 MHz digital analyzer with micro-grabber clips in hard case.",
        4,
        2400,
    ),
    (
        "KD-PRB-02",
        "Bench Breadboard & 5V Supply Kit",
        "Probes & Power",
        "830-tie breadboard, dual-rail 3.3V/5V regulator, and solid wire.",
        12,
        750,
    ),
    (
        "KD-GDE-01",
        "Embedded Debugging Reference Booklet",
        "Lab Guides",
        "Spiral-bound UART, SPI, I2C, and multimeter quick-check manual.",
        15,
        300,
    ),
]


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Open a SQLite connection configured with row factory."""
    target = db_path or DEFAULT_APP_DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: Path | None = None) -> None:
    """Create schema tables if they do not exist and seed when empty."""
    conn = get_connection(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                full_name TEXT NOT NULL,
                roll_number TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'student',
                is_locked INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sku TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                summary TEXT NOT NULL,
                stock INTEGER NOT NULL,
                deposit_pkr INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_email TEXT NOT NULL,
                tray_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_code TEXT UNIQUE NOT NULL,
                user_email TEXT NOT NULL,
                full_name TEXT NOT NULL,
                roll_number TEXT NOT NULL,
                lab_room TEXT NOT NULL,
                pickup_method TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                items_json TEXT NOT NULL,
                total_deposit INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'Confirmed',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS custom_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_code TEXT UNIQUE NOT NULL,
                user_email TEXT NOT NULL,
                requester_name TEXT NOT NULL,
                contact_email TEXT NOT NULL,
                roll_number TEXT NOT NULL,
                category TEXT NOT NULL,
                item_title TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                priority TEXT NOT NULL,
                justification TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending Review',
                created_at TEXT NOT NULL
            );
            """
        )
        existing_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if existing_users == 0:
            seed_data(conn)
        conn.commit()
    finally:
        conn.close()


def seed_data(conn: sqlite3.Connection) -> None:
    """Insert baseline users and catalog items."""
    conn.executemany(
        """
        INSERT INTO users (email, password, full_name, roll_number, role, is_locked)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        SEED_USERS,
    )
    conn.executemany(
        """
        INSERT INTO items (sku, name, category, summary, stock, deposit_pkr)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        SEED_ITEMS,
    )


def reset_db(db_path: Path | None = None) -> dict[str, Any]:
    """Wipe runtime data and re-seed initial catalog and user accounts."""
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        conn.executescript(
            """
            DELETE FROM custom_requests;
            DELETE FROM orders;
            DELETE FROM sessions;
            DELETE FROM items;
            DELETE FROM users;
            DELETE FROM sqlite_sequence WHERE name IN ('users', 'items', 'orders', 'custom_requests');
            """
        )
        seed_data(conn)
        conn.commit()
        count = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        return {"status": "reset", "items_count": count}
    finally:
        conn.close()
