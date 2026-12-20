from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from datetime import datetime

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from backend.database.db import (
    get_all_settings,
    get_due_medications,
    get_readings,
    get_symptoms,
    initialize_database,
    initialize_medication_tables,
    save_reading,
    save_symptom,
)
from monitoring.monitoring_engine import evaluate_reading, evaluate_symptoms
from monitoring.speech_to_text import transcribe_audio


st.set_page_config(
    page_title="Lupus Guard",
    page_icon="LG",
    layout="wide",
    initial_sidebar_state="expanded",
)

initialize_database()
initialize_medication_tables()
settings = get_all_settings()


def inject_styles():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');
        html, body, [class*="css"]  { font-family: 'Manrope', sans-serif; }
        .stApp {
            background:
                radial-gradient(circle at top left, rgba(186, 230, 253, 0.55), transparent 28%),
                radial-gradient(circle at top right, rgba(216, 180, 254, 0.35), transparent 24%),
                linear-gradient(180deg, #f7fbff 0%, #f3f7fb 45%, #eef4f8 100%);
        }
        .block-container { padding-top: 1.6rem; padding-bottom: 2rem; max-width: 1400px; }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0f766e 0%, #115e59 100%);
            border-right: 1px solid rgba(255,255,255,0.08);
        }
        [data-testid="stSidebar"] * { color: #ecfeff !important; }
        [data-testid="stSidebar"] .stTextArea textarea,
        [data-testid="stSidebar"] [data-baseweb="input"] input {
            color: #134e4a !important;
            background: #f0fdfa !important;
        }
        [data-testid="stSidebar"] [data-testid="stFileUploader"] section { background: rgba(255,255,255,0.08); }
        .hero {
            padding: 1.6rem 1.8rem; border-radius: 22px;
            background: linear-gradient(135deg, #134e4a 0%, #0f766e 45%, #0891b2 100%);
            color: white; box-shadow: 0 18px 40px rgba(15, 118, 110, 0.18); margin-bottom: 1.2rem;
        }
        .hero h1 { margin: 0; font-size: 2.2rem; font-weight: 800; color: white; }
        .hero p { margin: 0.35rem 0 0 0; color: rgba(236,254,255,0.92); font-size: 1rem; }
        .hero-meta { margin-top: 0.9rem; display: inline-block; padding: 0.35rem 0.8rem; border-radius: 999px; background: rgba(255,255,255,0.14); color: #ecfeff; font-size: 0.85rem; }
        .card { background: rgba(255,255,255,0.88); border: 1px solid rgba(148, 163, 184, 0.18); border-radius: 18px; padding: 1rem 1.1rem; box-shadow: 0 8px 24px rgba(15, 23, 42, 0.04); }
        .metric-label { color: #64748b; font-size: 0.82rem; font-weight: 700; text-transform: uppercase; letter-spacing: .04em; }
        .metric-value { color: #0f172a; font-size: 1.9rem; font-weight: 800; margin: 0.2rem 0; }
        .metric-unit { color: #0f766e; font-size: 0.85rem; font-weight: 600; }
        .section-title { font-size: 1.2rem; font-weight: 800; color: #134e4a; margin: 0.2rem 0 0.2rem 0; }
        .section-sub { color: #64748b; margin-bottom: 0.8rem; font-size: 0.95rem; }
        .status-pill { display: inline-block; padding: 0.45rem 0.9rem; border-radius: 999px; font-weight: 700; font-size: 0.9rem; margin: 0.2rem 0 0.8rem 0; }
        .status-ok { background: #dcfce7; color: #166534; }
        .status-review { background: #fef3c7; color: #92400e; }
        .status-warn { background: #fee2e2; color: #991b1b; }
        .small-note { color: #64748b; font-size: 0.86rem; }
        .action-item { padding: 0.7rem 0; border-bottom: 1px solid #e2e8f0; }
        .action-item:last-child { border-bottom: none; }
        div.stButton > button { border-radius: 12px; font-weight: 700; border: none; background: linear-gradient(135deg, #0f766e, #0891b2); color: white; padding: 0.6rem 1rem; }
        div.stButton > button:hover { opacity: 0.95; color: white; }
        [data-testid="stSidebar"] div.stButton > button { background: #ecfeff; color: #115e59 !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def load_history():
    records = get_readings(limit=5000)
    if records:
        df = pd.DataFrame(records)
        df = df.rename(columns={"timestamp": "Time", "heart_rate": "Heart Rate", "hrv": "HRV", "skin_temperature": "Temperature", "uv_index": "UV", "activity": "Activity"})
        df["Time"] = pd.to_datetime(df["Time"])
        return df

    np.random.seed(42)
    hours = pd.date_range(end=datetime.now(), periods=24, freq="h")
    df = pd.DataFrame({
        "Time": hours,
        "Heart Rate": np.random.normal(75, 7, 24),
        "HRV": np.random.normal(48, 6, 24),
        "Temperature": np.random.normal(36.7, 0.2, 24),
        "UV": np.random.uniform(0, 8, 24),
        "Activity": np.random.randint(500, 5000, 24),
    })
    for _, reading in df.iterrows():
        save_reading(reading)
    return df


def status_class(status):
    if status == "Attention" or status == "Data quality issue":
        return "status-warn"
    if status == "Review":
        return "status-review"
    return "status-ok"


inject_styles()

if "history" not in st.session_state:
    st.session_state.history = load_history()

history = st.session_state.history
latest = history.iloc[-1]

# Care actions: due meds
reminder_window = int(float(settings.get("reminder_window_minutes", 60)))
due_meds = get_due_medications(window_minutes=reminder_window)

with st.sidebar:
    st.markdown("## Lupus Guard")
    st.caption("Personal health monitoring prototype")
    st.divider()
    st.markdown("### Symptom check-in")
    fatigue = st.slider("Fatigue", 0, 10, 2)
    joint_pain = st.slider("Joint pain", 0, 10, 1)
    skin_symptoms = st.slider("Skin symptoms", 0, 10, 1)

    st.markdown("**Describe symptoms by voice**")
    audio_input = getattr(st, "audio_input", None)
    voice_note = audio_input("Record a short voice note") if audio_input else None
    if audio_input is None:
        st.info("Voice input needs a newer Streamlit version. You can still type notes below.")

    transcript = st.session_state.get("symptom_transcript", "")
    if voice_note is not None and st.button("Transcribe voice note", use_container_width=True):
        try:
            with st.spinner("Transcribing with Whisper (small)..."):
                transcript = transcribe_audio(voice_note.getvalue(), suffix=".wav")
            st.session_state["symptom_transcript"] = transcript
            if transcript:
                st.success("Voice note transcribed.")
            else:
                st.warning("No speech detected.")
        except Exception as exc:
            st.error(f"Transcription failed: {exc}")

    if transcript:
        st.markdown("**Transcript (saved with entry)**")
        st.write(transcript)

    notes = st.text_area("Additional notes", placeholder="Anything else you want to record...")
    if st.button("Save symptom entry", use_container_width=True):
        result = evaluate_symptoms(fatigue, joint_pain, skin_symptoms)
        save_symptom(fatigue, joint_pain, skin_symptoms, notes, transcript)
        st.session_state["symptom_transcript"] = ""
        st.success("Symptom entry saved.")
        for alert in result.get("alerts", []):
            st.warning(alert)


st.markdown(
    f"""
    <div class="hero">
        <h1>Lupus Guard</h1>
        <p>Smart monitoring and symptom awareness for everyday lupus care.</p>
        <div class="hero-meta">Last updated: {datetime.now().strftime('%d %B %Y, %H:%M:%S')}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Care action notifications
if due_meds:
    names = ", ".join(m["name"] for m in due_meds[:4])
    st.warning(f"Medication reminder: due now/soon — {names}. Go to the Medication page to record a dose.")

top_left, top_right = st.columns([3, 1])
with top_left:
    st.markdown('<div class="section-title">Live sensor overview</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Simulated wearable readings for prototype monitoring.</div>', unsafe_allow_html=True)
with top_right:
    st.write("")
    if st.button("Refresh simulated readings", use_container_width=True):
        new_row = {
            "Time": datetime.now(),
            "Heart Rate": float(np.random.normal(75, 7)),
            "HRV": float(np.random.normal(48, 6)),
            "Temperature": float(np.random.normal(36.7, 0.2)),
            "UV": float(np.random.uniform(0, 11)),
            "Activity": int(np.random.randint(500, 5000)),
        }
        save_reading(new_row)
        st.session_state.history = pd.concat([st.session_state.history, pd.DataFrame([new_row])], ignore_index=True)
        st.rerun()

metrics = [
    ("Heart Rate", latest["Heart Rate"], "BPM"),
    ("HRV", latest["HRV"], "ms"),
    ("Skin Temperature", latest["Temperature"], "°C"),
    ("UV Exposure", latest["UV"], "UV index"),
    ("Activity", latest["Activity"], "steps"),
]
cols = st.columns(5)
for col, (label, value, unit) in zip(cols, metrics):
    with col:
        st.markdown(
            f"""<div class="card"><div class="metric-label">{label}</div><div class="metric-value">{value:.1f}</div><div class="metric-unit">{unit}</div></div>""",
            unsafe_allow_html=True,
        )

st.write("")

main_left, main_right = st.columns([1.2, 1])
with main_left:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Monitoring & awareness</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Explainable prototype rules based on the latest reading and your baseline.</div>', unsafe_allow_html=True)

    baseline = None
    if len(history) > 1:
        previous = history.iloc[:-1]
        baseline = {"HRV": float(previous["HRV"].mean()), "Temperature": float(previous["Temperature"].mean())}

    monitoring_result = evaluate_reading(latest.to_dict(), baseline, settings=settings)
    status = monitoring_result["status"]
    st.markdown(f'<span class="status-pill {status_class(status)}">{status}</span>', unsafe_allow_html=True)

    if monitoring_result["alerts"]:
        for alert in monitoring_result["alerts"]:
            msg = f'{alert["category"]}: {alert["message"]}'
            if alert["level"] == "warning":
                st.warning(msg)
            else:
                st.info(msg)
    else:
        st.success("No unusual signals detected by the prototype rules.")

    for observation in monitoring_result["observations"]:
        st.caption(observation)

    st.markdown('<div class="small-note">Prototype monitoring only. Thresholds are configurable in Insights and are not clinically validated.</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

with main_right:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Care actions</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Reminders and suggested next steps.</div>', unsafe_allow_html=True)
    if due_meds:
        for med in due_meds:
            st.markdown(f"<div class='action-item'><strong>{med['name']}</strong><br><span class='small-note'>Due around {med['due_at']} · {med.get('dosage') or 'Dose not specified'}</span></div>", unsafe_allow_html=True)
        st.caption("Mark doses in the Medication page.")
    else:
        st.success("No medication reminders due right now.")

    actions = []
    for alert in monitoring_result.get("alerts", []):
        if alert["category"] == "UV exposure":
            actions.append("High UV detected: use sun protection and limit direct exposure.")
        elif alert["category"] == "Heart rate":
            actions.append("Heart rate is above your threshold: rest and recheck.")
        elif alert["category"] == "HRV":
            actions.append("HRV is below baseline: consider rest and hydration.")
        elif alert["category"] == "Temperature":
            actions.append("Temperature is above baseline: monitor how you feel and log symptoms.")
    if actions:
        st.markdown("**Suggested now**")
        for a in actions[:4]:
            st.write(f"- {a}")
    st.markdown('<div class="small-note">See the Insights page for trends, correlations, and report export.</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

st.write("")
st.markdown('<div class="card">', unsafe_allow_html=True)
st.markdown('<div class="section-title">Personal baseline & quick summary</div>', unsafe_allow_html=True)
b1, b2, b3, b4 = st.columns(4)
if baseline:
    b1.metric("Avg HRV baseline", f"{baseline['HRV']:.1f} ms")
    b2.metric("Avg temp baseline", f"{baseline['Temperature']:.2f} °C")
else:
    b1.metric("Avg HRV baseline", "n/a")
    b2.metric("Avg temp baseline", "n/a")
recent = history.tail(24)
b3.metric("24-reading avg HR", f"{recent['Heart Rate'].mean():.1f} BPM")
b4.metric("24-reading max UV", f"{recent['UV'].max():.1f}")
st.markdown('</div>', unsafe_allow_html=True)

st.write("")
st.markdown('<div class="card">', unsafe_allow_html=True)
st.markdown('<div class="section-title">Historical trends</div>', unsafe_allow_html=True)
st.markdown('<div class="section-sub">Track how readings change over time.</div>', unsafe_allow_html=True)
chart_options = {"Heart Rate": ("BPM", "#0f766e"), "HRV": ("ms", "#0891b2"), "Temperature": ("°C", "#7c3aed"), "UV": ("UV index", "#f59e0b"), "Activity": ("steps", "#2563eb")}
selected = st.selectbox("Choose a measurement", list(chart_options.keys()))
unit, color = chart_options[selected]
fig = go.Figure()
fig.add_trace(go.Scatter(x=history["Time"], y=history[selected], mode="lines+markers", name=selected, line=dict(color=color, width=3), marker=dict(size=6, color=color), fill="tozeroy", fillcolor="rgba(15,118,110,0.08)"))
fig.update_layout(height=360, template="plotly_white", margin=dict(l=20, r=20, t=20, b=20), xaxis_title="Time", yaxis_title=unit, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
st.plotly_chart(fig, use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)

st.write("")
st.markdown('<div class="card">', unsafe_allow_html=True)
st.markdown('<div class="section-title">Saved symptom records</div>', unsafe_allow_html=True)
st.markdown('<div class="section-sub">Includes your voice transcript when provided.</div>', unsafe_allow_html=True)
symptoms = get_symptoms(limit=100)
if symptoms:
    symptom_df = pd.DataFrame(symptoms)
    preferred = ["timestamp", "fatigue", "joint_pain", "skin_symptoms", "transcript", "notes"]
    cols_order = [c for c in preferred if c in symptom_df.columns] + [c for c in symptom_df.columns if c not in preferred]
    st.dataframe(symptom_df[cols_order], use_container_width=True, hide_index=True)
else:
    st.info("No symptom records have been saved yet.")
st.markdown('</div>', unsafe_allow_html=True)

st.markdown("""<div style="margin-top:1rem; padding: 0.2rem 0.2rem; color:#64748b; font-size:0.86rem;"><strong>Lupus Guard</strong> · Software prototype · Simulated sensor data · For monitoring and awareness only, not medical diagnosis.</div>""", unsafe_allow_html=True)
