import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "data" / "lupus_guard.db"

DEFAULT_SETTINGS = {
    "hr_high": "100",
    "uv_high": "6",
    "uv_moderate": "3",
    "temp_delta": "0.8",
    "hrv_drop_ratio": "0.75",
    "reminder_window_minutes": "60",
    "serial_port": "",
    "baud_rate": "115200",
    "data_source": "arduino",
    "tts_enabled": "1",
}


@contextmanager
def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _ensure_column(conn, table, column, definition):
    existing = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in existing:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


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
        _ensure_column(conn, "sensor_readings", "source", "TEXT DEFAULT 'unknown'")
        _ensure_column(conn, "sensor_readings", "device_alert", "INTEGER")
        conn.execute("UPDATE sensor_readings SET source = 'unknown' WHERE source IS NULL")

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
        _ensure_column(conn, "symptom_entries", "transcript", "TEXT")
        _ensure_column(conn, "symptom_entries", "assistant_reply", "TEXT")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        for key, value in DEFAULT_SETTINGS.items():
            conn.execute(
                "INSERT OR IGNORE INTO app_settings (key, value) VALUES (?, ?)",
                (key, value),
            )

        existing_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(symptom_entries)").fetchall()
        }
        if "transcript" not in existing_columns:
            conn.execute("ALTER TABLE symptom_entries ADD COLUMN transcript TEXT")


def save_reading(reading, source="unknown", device_alert=None):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO sensor_readings (
                timestamp, heart_rate, hrv,
                skin_temperature, uv_index, activity,
                source, device_alert
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            reading.get("Time", datetime.now()).isoformat()
            if isinstance(reading.get("Time"), datetime)
            else str(reading.get("Time")),
            float(reading["Heart Rate"]),
            float(reading["HRV"]),
            float(reading["Temperature"]),
            float(reading["UV"]),
            int(reading["Activity"]),
            source,
            None if device_alert is None else int(device_alert)
        ))


def save_symptom(fatigue, joint_pain, skin_symptoms, notes="", transcript="", assistant_reply=""):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO symptom_entries (
                timestamp, fatigue, joint_pain,
                skin_symptoms, notes, transcript, assistant_reply
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.now().isoformat(),
            fatigue,
            joint_pain,
            skin_symptoms,
            notes,
            transcript,
            assistant_reply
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


def get_setting(key, default=None):
    with get_connection() as conn:
        row = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
    if row is None:
        return DEFAULT_SETTINGS.get(key, default)
    return row["value"]


def set_setting(key, value):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO app_settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, str(value)),
        )


def get_all_settings():
    settings = dict(DEFAULT_SETTINGS)
    with get_connection() as conn:
        rows = conn.execute("SELECT key, value FROM app_settings").fetchall()
    for row in rows:
        settings[row["key"]] = row["value"]
    return settings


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
        _ensure_column(conn, "medications", "reminder_time", "TEXT")
        _ensure_column(conn, "medications", "reminders_enabled", "INTEGER DEFAULT 0")
        _ensure_column(conn, "medications", "active", "INTEGER DEFAULT 1")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS medication_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                medication_id INTEGER NOT NULL,
                taken_at TEXT NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY (medication_id) REFERENCES medications(id)
            )
        """)


def add_medication(name, dosage, frequency, notes="", reminder_time="", reminders_enabled=False):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO medications
            (name, dosage, frequency, notes, created_at, reminder_time, reminders_enabled, active)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1)
        """, (
            name,
            dosage,
            frequency,
            notes,
            datetime.now().isoformat(),
            reminder_time or None,
            1 if reminders_enabled else 0,
        ))


def update_medication_reminder(medication_id, reminder_time, reminders_enabled):
    with get_connection() as conn:
        conn.execute("""
            UPDATE medications
            SET reminder_time = ?, reminders_enabled = ?
            WHERE id = ?
        """, (reminder_time or None, 1 if reminders_enabled else 0, medication_id))


def set_medication_active(medication_id, active):
    with get_connection() as conn:
        conn.execute("UPDATE medications SET active = ? WHERE id = ?", (1 if active else 0, medication_id))


def get_medications(include_inactive=False):
    query = "SELECT * FROM medications"
    if not include_inactive:
        query += " WHERE COALESCE(active, 1) = 1"
    query += " ORDER BY id DESC"
    with get_connection() as conn:
        rows = conn.execute(query).fetchall()
    return [dict(row) for row in rows]


def log_medication(medication_id, status):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO medication_logs (medication_id, taken_at, status)
            VALUES (?, ?, ?)
        """, (medication_id, datetime.now().isoformat(), status))


def get_medication_logs(limit=200):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                medication_logs.id,
                medications.name,
                medications.dosage,
                medication_logs.taken_at,
                medication_logs.status
            FROM medication_logs
            JOIN medications ON medications.id = medication_logs.medication_id
            ORDER BY medication_logs.id DESC
            LIMIT ?
        """, (limit,)).fetchall()
    return [dict(row) for row in rows]


def get_adherence_stats(days=7):
    since = (datetime.now() - timedelta(days=days)).isoformat()
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT medications.id, medications.name,
                   SUM(CASE WHEN medication_logs.status = 'Taken' THEN 1 ELSE 0 END) AS taken_count,
                   SUM(CASE WHEN medication_logs.status = 'Missed' THEN 1 ELSE 0 END) AS missed_count,
                   COUNT(medication_logs.id) AS total_count
            FROM medications
            LEFT JOIN medication_logs
                ON medications.id = medication_logs.medication_id
                AND medication_logs.taken_at >= ?
            WHERE COALESCE(medications.active, 1) = 1
            GROUP BY medications.id, medications.name
            ORDER BY medications.name
        """, (since,)).fetchall()
    stats = []
    for row in rows:
        item = dict(row)
        total = item["total_count"] or 0
        taken = item["taken_count"] or 0
        item["adherence_pct"] = round((taken / total) * 100, 1) if total else None
        stats.append(item)
    return stats


def get_due_medications(window_minutes=60):
    now = datetime.now()
    window = timedelta(minutes=window_minutes)
    meds = get_medications(include_inactive=False)
    due = []
    with get_connection() as conn:
        for med in meds:
            if not med.get("reminders_enabled") or not med.get("reminder_time"):
                continue
            try:
                hour, minute = [int(x) for x in str(med["reminder_time"]).split(":")[:2]]
            except ValueError:
                continue
            due_at = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            delta = abs(now - due_at)
            if delta <= window:
                day_start = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
                row = conn.execute("""
                    SELECT id FROM medication_logs
                    WHERE medication_id = ? AND status = 'Taken' AND taken_at >= ?
                    LIMIT 1
                """, (med["id"], day_start)).fetchone()
                if row is None:
                    item = dict(med)
                    item["due_at"] = due_at.strftime("%H:%M")
                    due.append(item)
    return due
