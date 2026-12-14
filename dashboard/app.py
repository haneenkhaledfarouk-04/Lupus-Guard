
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime

from backend.database.db import (
    initialize_database,
    save_reading,
    save_symptom,
    get_readings,
    get_symptoms
)

from monitoring.monitoring_engine import (
    evaluate_reading,
    evaluate_symptoms
)


# --------------------------------------------------
# INITIALIZATION
# --------------------------------------------------

st.set_page_config(
    page_title="Lupus Guard",
    page_icon="💙",
    layout="wide"
)

initialize_database()


# --------------------------------------------------
# SENSOR HISTORY
# --------------------------------------------------

def load_history():

    records = get_readings(limit=5000)

    if records:
        df = pd.DataFrame(records)

        df = df.rename(columns={
            "timestamp": "Time",
            "heart_rate": "Heart Rate",
            "hrv": "HRV",
            "skin_temperature": "Temperature",
            "uv_index": "UV",
            "activity": "Activity"
        })

        df["Time"] = pd.to_datetime(df["Time"])

        return df

    # Generate initial demonstration data
    np.random.seed(42)

    hours = pd.date_range(
        end=datetime.now(),
        periods=24,
        freq="h"
    )

    df = pd.DataFrame({
        "Time": hours,
        "Heart Rate": np.random.normal(75, 7, 24),
        "HRV": np.random.normal(48, 6, 24),
        "Temperature": np.random.normal(36.7, 0.2, 24),
        "UV": np.random.uniform(0, 8, 24),
        "Activity": np.random.randint(500, 5000, 24)
    })

    # Save initial simulated readings
    for _, reading in df.iterrows():
        save_reading(reading)

    return df


if "history" not in st.session_state:
    st.session_state.history = load_history()


history = st.session_state.history
latest = history.iloc[-1]


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("LUPUS GUARD")
st.sidebar.caption("Personal health monitoring prototype")

st.sidebar.divider()

st.sidebar.subheader("Symptom Tracker")

fatigue = st.sidebar.slider("Fatigue", 0, 10, 2)
joint_pain = st.sidebar.slider("Joint pain", 0, 10, 1)
skin_symptoms = st.sidebar.slider("Skin symptoms", 0, 10, 1)

notes = st.sidebar.text_area("Additional notes")

if st.sidebar.button("Save symptom entry", use_container_width=True):

    result = evaluate_symptoms(
        fatigue,
        joint_pain,
        skin_symptoms
    )

    save_symptom(
        fatigue,
        joint_pain,
        skin_symptoms,
        notes
    )

    st.sidebar.success("Symptom entry saved to database.")

    if result["alerts"]:
        for alert in result["alerts"]:
            st.sidebar.warning(alert)


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("Lupus Guard")

st.caption(
    "Smart wearable monitoring and health awareness system"
)

st.write(
    f"Last updated: {datetime.now().strftime('%d %B %Y, %H:%M:%S')}"
)


# --------------------------------------------------
# SIMULATED SENSOR REFRESH
# --------------------------------------------------

if st.button("Refresh simulated readings"):

    new_row = {
        "Time": datetime.now(),
        "Heart Rate": float(np.random.normal(75, 7)),
        "HRV": float(np.random.normal(48, 6)),
        "Temperature": float(np.random.normal(36.7, 0.2)),
        "UV": float(np.random.uniform(0, 11)),
        "Activity": int(np.random.randint(500, 5000))
    }

    # Save permanently
    save_reading(new_row)

    # Update dashboard history
    st.session_state.history = pd.concat(
        [
            st.session_state.history,
            pd.DataFrame([new_row])
        ],
        ignore_index=True
    )

    st.rerun()


# --------------------------------------------------
# SENSOR OVERVIEW
# --------------------------------------------------

st.subheader("Live Sensor Overview")

col1, col2, col3, col4, col5 = st.columns(5)

metrics = [
    (col1, "Heart Rate", latest["Heart Rate"], "BPM"),
    (col2, "HRV", latest["HRV"], "ms"),
    (col3, "Skin Temperature", latest["Temperature"], "°C"),
    (col4, "UV Exposure", latest["UV"], "UV index"),
    (col5, "Activity", latest["Activity"], "steps")
]

for col, label, value, unit in metrics:
    col.metric(
        label,
        f"{value:.1f}",
        help=f"Measurement unit: {unit}"
    )


# --------------------------------------------------
# MONITORING ENGINE
# --------------------------------------------------

st.divider()

st.subheader("Monitoring & Awareness")

baseline = None

if len(history) > 1:

    previous = history.iloc[:-1]

    baseline = {
        "HRV": float(previous["HRV"].mean()),
        "Temperature": float(previous["Temperature"].mean())
    }


monitoring_result = evaluate_reading(
    latest.to_dict(),
    baseline
)

st.write("Monitoring status:", monitoring_result["status"])

if monitoring_result["alerts"]:

    for alert in monitoring_result["alerts"]:

        if alert["level"] == "warning":
            st.warning(
                f'{alert["category"]}: {alert["message"]}'
            )
        else:
            st.info(
                f'{alert["category"]}: {alert["message"]}'
            )

else:
    st.success("No unusual signals detected by the prototype rules.")

for observation in monitoring_result["observations"]:
    st.caption(observation)

st.caption(
    "Prototype monitoring only. These thresholds are not clinically "
    "validated and cannot diagnose or predict lupus flares."
)


# --------------------------------------------------
# HISTORICAL SENSOR TRENDS
# --------------------------------------------------

st.divider()

st.subheader("Historical Sensor Trends")

chart_options = {
    "Heart Rate": "BPM",
    "HRV": "ms",
    "Temperature": "°C",
    "UV": "UV index",
    "Activity": "steps"
}

selected = st.selectbox(
    "Choose a measurement",
    list(chart_options.keys())
)

fig = go.Figure()

fig.add_trace(go.Scatter(
    x=history["Time"],
    y=history[selected],
    mode="lines+markers",
    name=selected
))

fig.update_layout(
    height=350,
    template="plotly_white",
    xaxis_title="Time",
    yaxis_title=chart_options[selected]
)

st.plotly_chart(fig, use_container_width=True)


# --------------------------------------------------
# SYMPTOM HISTORY
# --------------------------------------------------

st.divider()

st.subheader("Saved Symptom Records")

symptoms = get_symptoms(limit=100)

if symptoms:

    symptom_df = pd.DataFrame(symptoms)

    st.dataframe(
        symptom_df,
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("No symptom records have been saved yet.")


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "LUPUS GUARD | Software prototype | Simulated sensor data"
)

st.caption(
    "For monitoring and awareness only. Not a medical diagnosis."
)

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
                FOREIGN KEY (medication_id) REFERENCES medications(id)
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
