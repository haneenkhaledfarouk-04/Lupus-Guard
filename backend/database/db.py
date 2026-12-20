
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

        existing_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(symptom_entries)").fetchall()
        }
        if "transcript" not in existing_columns:
            conn.execute("ALTER TABLE symptom_entries ADD COLUMN transcript TEXT")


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


def save_symptom(fatigue, joint_pain, skin_symptoms, notes="", transcript=""):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO symptom_entries (
                timestamp, fatigue, joint_pain,
                skin_symptoms, notes, transcript
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            datetime.now().isoformat(),
            fatigue,
            joint_pain,
            skin_symptoms,
            notes,
            transcript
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
def initialize_medication_tables():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS medications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                dosage TEXT,
                frequency TEXT,
                notes TEXT,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS medication_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                medication_id INTEGER NOT NULL,
                taken_at TEXT NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY (medication_id)
                REFERENCES medications(id)
            )
        """)


def add_medication(name, dosage, frequency, notes=""):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO medications
            (name, dosage, frequency, notes, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (
            name,
            dosage,
            frequency,
            notes,
            datetime.now().isoformat()
        ))


def get_medications():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM medications ORDER BY id DESC
        """).fetchall()

    return [dict(row) for row in rows]


def log_medication(medication_id, status):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO medication_logs
            (medication_id, taken_at, status)
            VALUES (?, ?, ?)
        """, (
            medication_id,
            datetime.now().isoformat(),
            status
        ))


def get_medication_logs():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                medication_logs.id,
                medications.name,
                medications.dosage,
                medication_logs.taken_at,
                medication_logs.status
            FROM medication_logs
            JOIN medications
            ON medications.id = medication_logs.medication_id
            ORDER BY medication_logs.id DESC
        """).fetchall()

    return [dict(row) for row in rows]