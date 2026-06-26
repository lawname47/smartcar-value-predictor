"""SQLite database helper functions."""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from werkzeug.security import check_password_hash, generate_password_hash

DATABASE_PATH = os.getenv("DATABASE_PATH", "database.db")
SCHEMA_PATH = "schema.sql"


def get_db_connection() -> sqlite3.Connection:
    """Create a SQLite connection with dictionary-like rows."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Initialize database tables from schema.sql."""
    schema_file = Path(SCHEMA_PATH)
    if not schema_file.exists():
        schema_file = Path(__file__).resolve().parent.parent / "schema.sql"

    with get_db_connection() as conn:
        conn.executescript(schema_file.read_text(encoding="utf-8"))
        conn.commit()


def insert_prediction(data: Dict[str, Any]) -> int:
    """Insert a prediction record and return its ID."""
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    fields = [
        "country", "currency", "brand", "model", "year", "mileage",
        "fuel_type", "transmission", "engine_capacity", "city",
        "assembly_type", "color", "condition", "predicted_price",
        "price_category", "remarks", "image_path",
    ]
    values = [data.get(field) for field in fields] + [created_at]
    placeholders = ", ".join(["?"] * (len(fields) + 1))

    with get_db_connection() as conn:
        cursor = conn.execute(
            f"""
            INSERT INTO predictions ({', '.join(fields)}, created_at)
            VALUES ({placeholders})
            """,
            values,
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_prediction(prediction_id: int) -> Optional[sqlite3.Row]:
    """Fetch one prediction by ID."""
    with get_db_connection() as conn:
        return conn.execute(
            "SELECT * FROM predictions WHERE id = ?", (prediction_id,)
        ).fetchone()


def insert_contact_message(name: str, email: str, subject: str, message: str) -> None:
    """Save a contact message."""
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_db_connection() as conn:
        conn.execute(
            """
            INSERT INTO contact_messages (name, email, subject, message, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (name, email, subject, message, created_at),
        )
        conn.commit()


def create_user(name: str, email: str, password: str) -> bool:
    """Create a user. Returns False if the email already exists."""
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    password_hash = generate_password_hash(password)
    try:
        with get_db_connection() as conn:
            conn.execute(
                """
                INSERT INTO users (name, email, password_hash, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (name, email.lower().strip(), password_hash, created_at),
            )
            conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False


def authenticate_user(email: str, password: str) -> Optional[sqlite3.Row]:
    """Return the user row if credentials are valid."""
    with get_db_connection() as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email.lower().strip(),)
        ).fetchone()
    if user and check_password_hash(user["password_hash"], password):
        return user
    return None
