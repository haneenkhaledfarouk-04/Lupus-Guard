
import sqlite3
from pathlib import Path
from datetime import datetime

# Store the database in the project's data folder
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "data" / "lupus_guard.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS sensor_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                heart_rate REAL,
                hrv REAL,
                skin_temperature REAL,
                uv_index REAL,
                activity INTEGER
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS symptom_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                fatigue INTEGER,
                joint_pain INTEGER,
                skin_symptoms INTEGER,
                notes TEXT
            )
        """)


def save_reading(reading):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO sensor_readings (
                timestamp, heart_rate, hrv,
                skin_temperature, uv_index, activity
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            reading.get("Time", datetime.now()).isoformat()
            if isinstance(reading.get("Time"), datetime)
            else str(reading.get("Time")),
            float(reading["Heart Rate"]),
            float(reading["HRV"]),
            float(reading["Temperature"]),
            float(reading["UV"]),
            int(reading["Activity"])
        ))


def save_symptom(fatigue, joint_pain, skin_symptoms, notes=""):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO symptom_entries (
                timestamp, fatigue, joint_pain,
                skin_symptoms, notes
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            datetime.now().isoformat(),
            fatigue,
            joint_pain,
            skin_symptoms,
            notes
        ))


def get_readings(limit=100):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM sensor_readings
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

    return [dict(row) for row in reversed(rows)]


def get_symptoms(limit=100):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM symptom_entries
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

    return [dict(row) for row in reversed(rows)]
