"""Seed test-data sources: Excel workbook, SQLite database, and Redis fixtures."""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path
from typing import Any

from openpyxl import Workbook

ROOT_DIR = Path(__file__).resolve().parents[1]
for candidate in (str(ROOT_DIR), str(ROOT_DIR / "src")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from omni_framework.core.config import FrameworkConfig
from omni_framework.core.data.redis_provider import RedisDataProvider

DATA_DIR = Path(__file__).resolve().parent
DEFAULT_EXCEL = DATA_DIR / "test_data.xlsx"
DEFAULT_DB = DATA_DIR / "omni_test.db"

EXCEL_LOGIN_USERS = [
    ["case_id", "email", "password", "expected_status", "expected_text"],
    ["valid_student", "student@kitdesk.edu", "Pass123!", "logged_in", "Muhammad Anas"],
    ["valid_ta", "ta@kitdesk.edu", "TaPass123!", "logged_in", "Bilal Tariq"],
    ["invalid_password", "student@kitdesk.edu", "Wrong999!", "error", "Incorrect email or password."],
    ["locked_account", "locked@kitdesk.edu", "Locked123!", "error", "on hold at the lab counter"],
]

EXCEL_SEARCH_QUERIES = [
    ["case_id", "query", "category", "in_stock_only", "expected_sku", "expect_empty"],
    ["esp32_search", "ESP32", "All", "false", "KD-MCU-01", "false"],
    ["sensor_category", "", "Sensors", "true", "KD-SNS-01", "false"],
    ["logic_sku", "KD-PRB-01", "Probes & Power", "true", "KD-PRB-01", "false"],
    ["missing_item", "QuantumFluxSensor", "All", "false", "", "true"],
]

EXCEL_REQUEST_FORMS = [
    [
        "case_id",
        "requester_name",
        "contact_email",
        "roll_number",
        "category",
        "item_title",
        "quantity",
        "priority",
        "justification",
        "agree_policy",
        "expected_outcome",
        "expected_message",
    ],
    [
        "valid_imu_request",
        "Muhammad Anas",
        "student@kitdesk.edu",
        "23F-3094",
        "New Component",
        "MPU-6050 6-Axis IMU",
        2,
        "Standard",
        "Needed for self-balancing robot PID lab demonstration.",
        "true",
        "success",
        "CR-",
    ],
    [
        "invalid_email_request",
        "Muhammad Anas",
        "not-an-email",
        "23F-3094",
        "New Component",
        "OLED Display 0.96",
        1,
        "Standard",
        "Testing display output over I2C bus.",
        "true",
        "error",
        "valid university email",
    ],
    [
        "invalid_roll_request",
        "Usman Bajwa",
        "usman@kitdesk.edu",
        "BADROLL",
        "3D Print / PCB",
        "Sensor Enclosure Bracket",
        3,
        "Urgent",
        "Mounting bracket for ultrasonic test rig.",
        "true",
        "error",
        "NNX-NNNN",
    ],
    [
        "unchecked_policy_request",
        "Muhammad Anas",
        "student@kitdesk.edu",
        "23F-3094",
        "Lab Manual Print",
        "STM32 Pinout Sheets",
        5,
        "Standard",
        "Printed lab reference sheets for bench group.",
        "false",
        "error",
        "lab return and safety policy",
    ],
]

DB_LOGIN_USERS = [
    ("db_usman_login", "usman@kitdesk.edu", "Pass123!", "Usman Bajwa", "23F-3010"),
    ("db_anas_login", "student@kitdesk.edu", "Pass123!", "Muhammad Anas", "23F-3094"),
]

DB_CHECKOUT_CASES = [
    (
        "valid_counter_checkout",
        "KD-MCU-01",
        1,
        "Muhammad Anas",
        "23F-3094",
        "Embedded Systems Lab",
        "counter",
        "CS3001 Lab 4",
        "confirmed",
        "KD-",
    ),
    (
        "valid_locker_checkout",
        "KD-SNS-01",
        2,
        "Usman Bajwa",
        "23F-3010",
        "Locker Bay B",
        "locker",
        "Evening robotics test",
        "confirmed",
        "KD-",
    ),
    (
        "invalid_roll_checkout",
        "KD-PRB-02",
        1,
        "Muhammad Anas",
        "INVALID",
        "EE Lab 204",
        "counter",
        "Negative validation check",
        "error",
        "NNX-NNNN",
    ),
]

REDIS_SEED_BUNDLES: dict[str, list[dict[str, Any]]] = {
    "session_profiles": [
        {
            "case_id": "anas_checkout_bundle",
            "email": "student@kitdesk.edu",
            "password": "Pass123!",
            "sku": "KD-MCU-02",
            "expected_initial_stock": 5,
            "target_qty": 2,
            "expected_total_text": "PKR 2400",
            "full_name": "Muhammad Anas",
            "roll_number": "23F-3094",
            "lab_room": "CS Project Room",
            "pickup_method": "counter",
            "notes": "Redis-backed quantity adjustment flow",
        }
    ],
    "request_drafts": [
        {
            "case_id": "redis_pcb_draft",
            "email": "usman@kitdesk.edu",
            "password": "Pass123!",
            "requester_name": "Usman Bajwa",
            "contact_email": "usman@kitdesk.edu",
            "roll_number": "23F-3010",
            "category": "3D Print / PCB",
            "item_title": "Custom H-Bridge Carrier PCB",
            "quantity": "4",
            "priority": "Urgent",
            "justification": "Two-layer motor driver carrier board for senior design bench test.",
        }
    ],
}


def seed_excel(path: Path = DEFAULT_EXCEL) -> Path:
    """Create or overwrite the framework Excel workbook with clean test-data sheets."""
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    default_ws = wb.active
    wb.remove(default_ws)

    sheets = {
        "login_users": EXCEL_LOGIN_USERS,
        "search_queries": EXCEL_SEARCH_QUERIES,
        "request_forms": EXCEL_REQUEST_FORMS,
    }
    for name, rows in sheets.items():
        ws = wb.create_sheet(title=name)
        for row in rows:
            ws.append(row)

    wb.save(path)
    wb.close()
    return path


def seed_sqlite(path: Path = DEFAULT_DB) -> Path:
    """Create or refresh the framework test-data SQLite database."""
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    try:
        conn.executescript(
            """
            DROP TABLE IF EXISTS login_users;
            DROP TABLE IF EXISTS checkout_cases;

            CREATE TABLE login_users (
                case_id TEXT PRIMARY KEY,
                email TEXT NOT NULL,
                password TEXT NOT NULL,
                expected_name TEXT NOT NULL,
                roll_number TEXT NOT NULL
            );

            CREATE TABLE checkout_cases (
                case_id TEXT PRIMARY KEY,
                sku TEXT NOT NULL,
                qty INTEGER NOT NULL,
                full_name TEXT NOT NULL,
                roll_number TEXT NOT NULL,
                lab_room TEXT NOT NULL,
                pickup_method TEXT NOT NULL,
                notes TEXT NOT NULL,
                expected_status TEXT NOT NULL,
                expected_token TEXT NOT NULL
            );
            """
        )
        conn.executemany(
            "INSERT INTO login_users VALUES (?, ?, ?, ?, ?)",
            DB_LOGIN_USERS,
        )
        conn.executemany(
            "INSERT INTO checkout_cases VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            DB_CHECKOUT_CASES,
        )
        conn.commit()
    finally:
        conn.close()
    return path


def seed_redis(provider: RedisDataProvider) -> None:
    """Populate Redis namespaces with fixture bundles."""
    for namespace, records in REDIS_SEED_BUNDLES.items():
        provider.seed_namespace(namespace, records)


def main() -> None:
    """Seed Excel, SQLite, and Redis stores using framework config."""
    cfg = FrameworkConfig.from_env()
    excel_file = seed_excel(cfg.excel_path)
    db_file = seed_sqlite(cfg.db_path)
    redis_prov = RedisDataProvider(cfg.redis_url, mode=cfg.redis_mode)
    redis_prov.connect()
    seed_redis(redis_prov)
    redis_prov.close()
    print(f"Seeded Excel: {excel_file}")
    print(f"Seeded SQLite: {db_file}")
    print(f"Seeded Redis ({redis_prov.backend_mode}): {len(REDIS_SEED_BUNDLES)} namespaces")


if __name__ == "__main__":
    main()
