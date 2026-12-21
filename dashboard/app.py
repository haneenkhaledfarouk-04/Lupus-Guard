import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from datetime import datetime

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
    set_setting,
)
from hardware.serial_reader import (
    ARDUINO_SOURCE,
    DEMO_SOURCE,
    REPLAY_SOURCE,
    SerialReader,
    list_serial_ports,
    parse_csv_text,
    read_single_line,
    reading_to_app_row,
    simulate_real_reading,
)
from monitoring.monitoring_engine import evaluate_reading, evaluate_symptoms
from monitoring.speech_to_text import transcribe_audio
from monitoring.tts import synthesize_speech
from monitoring.voice_assistant import format_reply, generate_recommendation

HISTORY_COLUMNS = ["Time", "Heart Rate", "HRV", "Temperature", "UV", "Activity", "source", "device_alert"]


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

        :root {
            color-scheme: light;
        }

        html, body, [class*="css"] {
            font-family: 'Manrope', sans-serif;
        }

        .stApp {
            background:
                radial-gradient(circle at top left, rgba(186, 230, 253, 0.55), transparent 28%),
                radial-gradient(circle at top right, rgba(216, 180, 254, 0.35), transparent 24%),
                linear-gradient(180deg, #f7fbff 0%, #f3f7fb 45%, #eef4f8 100%);
        }

        .block-container {
            padding-top: 1.6rem;
            padding-bottom: 2rem;
            max-width: 1400px;
        }

        [data-testid="stHeader"] {
            background: rgba(247, 251, 255, 0.95);
        }

        [data-testid="stHeader"] button {
            color: #134e4a !important;
        }

        [data-testid="stToolbar"] {
            color: #134e4a !important;
        }

        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0f766e 0%, #115e59 100%);
            border-right: 1px solid rgba(255,255,255,0.08);
        }

        [data-testid="stSidebar"] * {
            color: #ecfeff !important;
        }

        [data-testid="stSidebar"] .stTextArea textarea,
        [data-testid="stSidebar"] [data-baseweb="input"] input {
            background: #f0fdfa !important;
            color: #134e4a !important;
            border-radius: 10px !important;
            border: 1px solid #ccfbf1 !important;
            -webkit-text-fill-color: #134e4a !important;
        }

        [data-testid="stSidebar"] textarea::placeholder {
            color: #64748b !important;
            -webkit-text-fill-color: #64748b !important;
            opacity: 1 !important;
        }

        [data-testid="stSidebar"] div.stButton > button {
            background: #ecfeff !important;
            border: none !important;
            border-radius: 12px !important;
            color: #115e59 !important;
            font-weight: 800 !important;
            padding: 0.65rem 1rem !important;
        }

        [data-testid="stSidebar"] div.stButton > button *,
        [data-testid="stSidebar"] div.stButton > button p,
        [data-testid="stSidebar"] div.stButton > button span {
            color: #115e59 !important;
            -webkit-text-fill-color: #115e59 !important;
        }

        [data-testid="stSidebar"] div.stButton > button:hover {
            background: #ccfbf1 !important;
            border: none !important;
        }

        [data-testid="stSidebar"] [data-testid="stSlider"] {
            padding-bottom: 0.4rem;
        }

        [data-testid="stSidebar"] [data-testid="stAudioInput"] {
            background: #f0fdfa !important;
            border-radius: 12px !important;
            padding: 8px !important;
            color-scheme: light;
        }

        [data-testid="stSidebar"] [data-testid="stAudioInput"] * {
            color: #134e4a !important;
        }

        .hero {
            padding: 1.6rem 1.8rem;
            border-radius: 22px;
            background: linear-gradient(
                135deg,
                #134e4a 0%,
                #0f766e 45%,
                #0891b2 100%
            );
            color: white;
            box-shadow: 0 18px 40px rgba(15, 118, 110, 0.18);
            margin-bottom: 1.2rem;
        }

        .hero h1 {
            margin: 0;
            font-size: 2.2rem;
            font-weight: 800;
            color: white;
        }

        .hero p {
            margin: 0.35rem 0 0 0;
            color: rgba(236,254,255,0.92);
            font-size: 1rem;
        }

        .hero-meta {
            margin-top: 0.9rem;
            display: inline-block;
            padding: 0.35rem 0.8rem;
            border-radius: 999px;
            background: rgba(255,255,255,0.14);
            color: #ecfeff;
            font-size: 0.85rem;
        }

        .card {
            background: rgba(255,255,255,0.92);
            border: 1px solid rgba(148, 163, 184, 0.22);
            border-radius: 18px;
            padding: 1rem 1.1rem;
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.04);
        }

        .metric-label {
            color: #64748b;
            font-size: 0.82rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: .04em;
        }

        .metric-value {
            color: #0f172a;
            font-size: 1.9rem;
            font-weight: 800;
            margin: 0.2rem 0;
        }

        .metric-unit {
            color: #0f766e;
            font-size: 0.85rem;
            font-weight: 600;
        }

        .section-title {
            font-size: 1.2rem;
            font-weight: 800;
            color: #134e4a;
            margin: 0.2rem 0 0.2rem 0;
        }

        .section-sub {
            color: #64748b;
            margin-bottom: 0.8rem;
            font-size: 0.95rem;
        }

        .status-pill {
            display: inline-block;
            padding: 0.45rem 0.9rem;
            border-radius: 999px;
            font-weight: 700;
            font-size: 0.9rem;
            margin: 0.2rem 0 0.8rem 0;
        }

        .status-ok {
            background: #dcfce7;
            color: #166534;
        }

        .status-review {
            background: #fef3c7;
            color: #92400e;
        }

        .status-warn {
            background: #fee2e2;
            color: #991b1b;
        }

        .small-note {
            color: #64748b;
            font-size: 0.86rem;
        }

        [data-testid="stVerticalBlockBorderWrapper"] {
            background: rgba(255,255,255,0.94);
            border: 1px solid rgba(148,163,184,0.22) !important;
            border-radius: 18px !important;
            box-shadow: 0 8px 24px rgba(15,23,42,0.04);
            padding: 0.4rem;
        }

        div.stButton > button {
            border-radius: 12px !important;
            font-weight: 700 !important;
            border: none !important;
            background: linear-gradient(135deg, #0f766e, #0891b2) !important;
            color: white !important;
            padding: 0.6rem 1rem !important;
        }

        div.stButton > button * {
            color: white !important;
            -webkit-text-fill-color: white !important;
        }

        div.stButton > button:hover {
            opacity: 0.95;
        }

        .stTextArea textarea {
            background: #ffffff !important;
            color: #134e4a !important;
            border-radius: 10px !important;
        }

        .stTextArea textarea::placeholder {
            color: #94a3b8 !important;
            -webkit-text-fill-color: #94a3b8 !important;
            opacity: 1 !important;
        }

        [data-baseweb="select"] > div {
            background-color: #ffffff;
            border-radius: 10px;
        }

        [data-testid="stMetric"] {
            background: #f8fffe;
            border: 1px solid #d1e9e5;
            border-radius: 14px;
            padding: 12px;
        }

        [data-testid="stMetricLabel"],
        [data-testid="stMetricLabel"] p {
            color: #475569 !important;
            font-weight: 700 !important;
        }

        [data-testid="stMetricValue"],
        [data-testid="stMetricValue"] > div {
            color: #134e4a !important;
            font-weight: 800 !important;
            -webkit-text-fill-color: #134e4a !important;
        }

        [data-testid="stMetricDelta"] {
            color: #0f766e !important;
        }

        [data-testid="stDataFrame"] {
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            overflow: hidden;
        }

        </style>
        """,
        unsafe_allow_html=True,
    )


def load_history():
    records = get_readings(limit=5000)
    if not records:
        return pd.DataFrame(columns=HISTORY_COLUMNS)

    df = pd.DataFrame(records)
    df = df.rename(
        columns={
            "timestamp": "Time",
            "heart_rate": "Heart Rate",
            "hrv": "HRV",
            "skin_temperature": "Temperature",
            "uv_index": "UV",
            "activity": "Activity",
        }
    )
    for column in ["source", "device_alert"]:
        if column not in df.columns:
            df[column] = "unknown" if column == "source" else None
    df["Time"] = pd.to_datetime(df["Time"], errors="coerce")
    df = df.dropna(subset=["Time"])
    return df[HISTORY_COLUMNS].sort_values("Time").reset_index(drop=True)


def add_reading(row, source, device_alert=None):
    save_reading(row, source=source, device_alert=device_alert)
    incoming = pd.DataFrame([row])
    for column in HISTORY_COLUMNS:
        if column not in incoming.columns:
            incoming[column] = None
    current = st.session_state.get("history", pd.DataFrame(columns=HISTORY_COLUMNS))
    st.session_state.history = pd.concat([current, incoming], ignore_index=True)[HISTORY_COLUMNS]


def get_reader():
    reader = st.session_state.get("serial_reader")
    if reader is None:
        reader = SerialReader(
            settings.get("serial_port", "") or "",
            int(float(settings.get("baud_rate", "115200") or 115200)),
        )
        st.session_state.serial_reader = reader
    return reader


def status_class(status):
    if status in ["Attention", "Data quality issue"]:
        return "status-warn"
    if status == "Review":
        return "status-review"
    return "status-ok"


inject_styles()

reader = get_reader()
if reader.status == "connected":
    new_rows = reader.drain(limit=200)
    if new_rows:
        for row in new_rows:
            add_reading(reading_to_app_row(row, ARDUINO_SOURCE), ARDUINO_SOURCE, row.get("alert"))
        st.rerun()
    elif st.session_state.get("auto_refresh"):
        time.sleep(0.8)
        st.rerun()

if "history" not in st.session_state:
    st.session_state.history = load_history()

history = st.session_state.history
latest = history.iloc[-1].to_dict() if not history.empty else None
baseline = None
if len(history) > 1:
    previous = history.iloc[:-1]
    baseline = {
        "HRV": float(previous["HRV"].mean()),
        "Temperature": float(previous["Temperature"].mean()),
    }
monitoring_result = evaluate_reading(latest, baseline, settings=settings) if latest else None

reminder_window = int(float(settings.get("reminder_window_minutes", 60)))
due_meds = get_due_medications(window_minutes=reminder_window)

with st.sidebar:
    st.markdown("## Lupus Guard")
    st.caption("Personal health monitoring prototype")

    st.divider()

    st.markdown("### Device connection")

    ports = list_serial_ports()
    configured_port = settings.get("serial_port", "") or ""
    if ports:
        port_options = ports if configured_port in ports else [configured_port or ports[0]] + ports
        selected_port = st.selectbox("Serial port", port_options, index=0)
    else:
        selected_port = st.text_input(
            "Serial port",
            value=configured_port,
            placeholder="COM3 or /dev/ttyUSB0",
        )

    baud_rate = st.number_input(
        "Baud rate",
        min_value=9600,
        max_value=500000,
        value=int(float(settings.get("baud_rate", "115200") or 115200)),
        step=9600,
    )

    if st.button("Connect Arduino", use_container_width=True):
        if not selected_port:
            st.error("Choose or enter a serial port first.")
        else:
            set_setting("serial_port", selected_port)
            set_setting("baud_rate", baud_rate)
            reader = SerialReader(selected_port, baud_rate)
            st.session_state.serial_reader = reader
            if reader.start():
                st.success(f"Connected to {selected_port}.")
            else:
                st.error(f"Connection failed: {reader.last_error}")

    if st.button("Disconnect Arduino", use_container_width=True):
        reader.stop()
        st.session_state.auto_refresh = False
        st.success("Disconnected.")

    st.caption(f"Serial status: {reader.status}")
    if reader.last_error:
        st.caption(f"Last error: {reader.last_error}")

    if st.button("Read latest serial data", use_container_width=True):
        rows = reader.drain(limit=200)
        if not rows:
            st.info("No buffered serial rows yet.")
        else:
            for row in rows:
                add_reading(reading_to_app_row(row, ARDUINO_SOURCE), ARDUINO_SOURCE, row.get("alert"))
            st.success(f"Saved {len(rows)} Arduino row(s).")
            st.rerun()

    if st.button("Read one serial line", use_container_width=True):
        row = read_single_line(selected_port, baud_rate)
        if row is None:
            st.warning("No valid Arduino line received. Check port, baud rate, and CSV output.")
        else:
            add_reading(reading_to_app_row(row, ARDUINO_SOURCE), ARDUINO_SOURCE, row.get("alert"))
            st.success("Arduino reading saved.")
            st.rerun()

    st.session_state.auto_refresh = st.checkbox(
        "Auto-refresh while connected",
        value=bool(st.session_state.get("auto_refresh", False)),
    )

    if st.button("Add real-format demo reading", use_container_width=True):
        add_reading(simulate_real_reading(latest), DEMO_SOURCE)
        st.success("Demo reading saved and labelled as demo.")
        st.rerun()

    replay = st.file_uploader("Replay Arduino CSV", type=["csv", "txt"])
    if replay is not None and st.button("Import replay CSV", use_container_width=True):
        rows = parse_csv_text(replay.getvalue().decode("utf-8", errors="ignore"))
        if not rows:
            st.warning("No valid CSV rows found. Expected: timestamp,hr,hrv,temp,uv,activity,alert")
        else:
            for row in rows:
                add_reading(reading_to_app_row(row, REPLAY_SOURCE), REPLAY_SOURCE, row.get("alert"))
            st.success(f"Imported {len(rows)} row(s) as replay data.")
            st.rerun()

    st.divider()

    st.markdown("### Symptom check-in")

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

    transcript = st.text_area(
        "Voice transcript",
        value=transcript,
        key="transcript_editor",
        placeholder="Example: my joints hurt badly and I feel very tired",
    )
    st.session_state["symptom_transcript"] = transcript

    if st.button("Analyze voice & prepare reply", use_container_width=True):
        reply = generate_recommendation(
            transcript=transcript,
            latest=latest,
            monitoring_result=monitoring_result,
            due_meds=due_meds,
        )
        st.session_state["fatigue_slider"] = reply["scores"]["fatigue"]
        st.session_state["joint_pain_slider"] = reply["scores"]["joint_pain"]
        st.session_state["skin_symptoms_slider"] = reply["scores"]["skin_symptoms"]
        st.session_state["assistant_reply"] = reply
        st.success("Reply prepared and sliders updated.")

    fatigue = st.slider("Fatigue", 0, 10, 2, key="fatigue_slider")
    joint_pain = st.slider("Joint pain", 0, 10, 1, key="joint_pain_slider")
    skin_symptoms = st.slider("Skin symptoms", 0, 10, 1, key="skin_symptoms_slider")

    reply = st.session_state.get("assistant_reply")
    if reply:
        st.markdown("**Assistant reply**")
        st.caption(reply["summary"])
        for item in reply["recommendations"]:
            st.markdown(f"- {item}")
        if reply["urgency"] == "urgent":
            st.error("Urgent symptoms mentioned: seek immediate medical care.")
        if st.button("Speak reply", use_container_width=True):
            audio = synthesize_speech(format_reply(reply))
            if audio:
                st.audio(audio, format="audio/wav")
            else:
                st.error("Speech playback is unavailable. Install pyttsx3 and try again.")

    notes = st.text_area(
        "Additional notes",
        placeholder="Anything else you want to record...",
    )

    if st.button("Save symptom entry", use_container_width=True):
        result = evaluate_symptoms(fatigue, joint_pain, skin_symptoms)
        saved_reply = reply
        if saved_reply is None and transcript.strip():
            saved_reply = generate_recommendation(
                transcript=transcript,
                latest=latest,
                monitoring_result=monitoring_result,
                due_meds=due_meds,
            )
        save_symptom(
            fatigue,
            joint_pain,
            skin_symptoms,
            notes,
            transcript,
            format_reply(saved_reply) if saved_reply else "",
        )
        st.session_state["symptom_transcript"] = ""
        st.session_state["assistant_reply"] = None
        st.success("Symptom entry saved.")
        for alert in result.get("alerts", []):
            st.warning(alert)

source_label = str(latest.get("source", "unknown")).replace("_", " ") if latest else "no data yet"
st.markdown(
    f"""
    <div class="hero">
        <h1>Lupus Guard</h1>
        <p>Smart monitoring and symptom awareness for everyday lupus care.</p>
        <div class="hero-meta">
            Last updated: {datetime.now().strftime('%d %B %Y, %H:%M:%S')} · Data: {source_label}
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if due_meds:
    names = ", ".join(med["name"] for med in due_meds[:4])
    st.warning(f"Medication reminder: due now/soon — {names}. Go to the Medication page to record a dose.")

top_left, top_right = st.columns([3, 1])

with top_left:
    st.markdown(
        '<div class="section-title">Live sensor overview</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="section-sub">Arduino serial readings, CSV replay, and clearly labelled demo data.</div>',
        unsafe_allow_html=True,
    )

with top_right:
    if st.button("Read latest data", use_container_width=True):
        rows = reader.drain(limit=200)
        if rows:
            for row in rows:
                add_reading(reading_to_app_row(row, ARDUINO_SOURCE), ARDUINO_SOURCE, row.get("alert"))
            st.rerun()
        else:
            add_reading(simulate_real_reading(latest), DEMO_SOURCE)
            st.rerun()

if latest is None:
    st.info("No readings yet. Connect the Arduino or add a real-format demo reading in the sidebar.")
else:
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
                f"""
                <div class="card">
                    <div class="metric-label">{label}</div>
                    <div class="metric-value">{float(value):.1f}</div>
                    <div class="metric-unit">{unit}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

main_left, main_right = st.columns([1.2, 1])

with main_left:
    with st.container(border=True):
        st.markdown(
            '<div class="section-title">Monitoring & awareness</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="section-sub">Explainable prototype rules based on the latest reading and your baseline.</div>',
            unsafe_allow_html=True,
        )
        if monitoring_result is None:
            st.info("Monitoring needs at least one sensor reading.")
        else:
            status = monitoring_result["status"]
            st.markdown(
                f'<span class="status-pill {status_class(status)}">{status}</span>',
                unsafe_allow_html=True,
            )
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
        st.markdown(
            """
            <div class="small-note">
                Prototype monitoring only. Thresholds are configurable in Insights
                and cannot diagnose or predict lupus flares.
            </div>
            """,
            unsafe_allow_html=True,
        )

with main_right:
    with st.container(border=True):
        st.markdown(
            '<div class="section-title">Personal baseline</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="section-sub">Average from previous readings (used for comparison).</div>',
            unsafe_allow_html=True,
        )
        if baseline:
            b1, b2 = st.columns(2)
            b1.metric("Avg HRV", f"{baseline['HRV']:.1f} ms")
            b2.metric("Avg Temp", f"{baseline['Temperature']:.2f} °C")
        else:
            st.info("Baseline will appear after more readings are collected.")

        st.markdown(
            '<div class="section-title">Quick summary</div>',
            unsafe_allow_html=True,
        )
        if latest is None:
            st.info("Quick summary will appear after the first reading.")
        else:
            recent = history.tail(24)
            s1, s2 = st.columns(2)
            s1.metric("24-reading avg HR", f"{recent['Heart Rate'].mean():.1f} BPM")
            s2.metric("24-reading max UV", f"{recent['UV'].max():.1f}")

    with st.container(border=True):
        st.markdown(
            '<div class="section-title">Care actions</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="section-sub">Reminders and suggested next steps.</div>',
            unsafe_allow_html=True,
        )
        if due_meds:
            for med in due_meds:
                st.markdown(
                    f"<div class='action-item'><strong>{med['name']}</strong><br>"
                    f"<span class='small-note'>Due around {med['due_at']} · "
                    f"{med.get('dosage') or 'Dose not specified'}</span></div>",
                    unsafe_allow_html=True,
                )
        else:
            st.success("No medication reminders due right now.")

        actions = []
        for alert in (monitoring_result or {}).get("alerts", []):
            if alert["category"] == "UV exposure":
                actions.append("High UV detected: use sun protection and limit direct exposure.")
            elif alert["category"] == "Heart rate":
                actions.append("Heart rate is above your threshold: rest and recheck.")
            elif alert["category"] == "HRV":
                actions.append("HRV is below baseline: consider rest and hydration.")
            elif alert["category"] == "Temperature":
                actions.append("Temperature is above baseline: monitor how you feel and log symptoms.")
        for action in actions[:4]:
            st.markdown(f"- {action}")

        assistant_reply = st.session_state.get("assistant_reply")
        if assistant_reply:
            st.markdown("**Latest voice guidance**")
            st.caption(assistant_reply["summary"])
            for item in assistant_reply["recommendations"][:3]:
                st.markdown(f"- {item}")
        else:
            st.markdown(
                '<div class="small-note">Use the voice check-in in the sidebar to get spoken guidance.</div>',
                unsafe_allow_html=True,
            )

with st.container(border=True):
    st.markdown(
        '<div class="section-title">Historical trends</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="section-sub">Track how readings change over time.</div>',
        unsafe_allow_html=True,
    )
    if history.empty:
        st.info("No historical readings to chart yet.")
    else:
        chart_options = {
            "Heart Rate": ("BPM", "#0f766e"),
            "HRV": ("ms", "#0891b2"),
            "Temperature": ("°C", "#7c3aed"),
            "UV": ("UV index", "#f59e0b"),
            "Activity": ("steps", "#2563eb"),
        }
        selected = st.selectbox("Choose a measurement", list(chart_options.keys()))
        unit, color = chart_options[selected]
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=history["Time"],
                y=history[selected],
                mode="lines+markers",
                name=selected,
                line=dict(color=color, width=3),
                marker=dict(size=6, color=color),
                fill="tozeroy",
                fillcolor="rgba(15,118,110,0.08)",
            )
        )
        fig.update_layout(
            height=360,
            template="plotly_white",
            margin=dict(l=20, r=20, t=20, b=20),
            xaxis_title="Time",
            yaxis_title=unit,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Manrope", color="#475569"),
        )
        st.plotly_chart(fig, use_container_width=True)

with st.container(border=True):
    st.markdown(
        '<div class="section-title">Saved symptom records</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="section-sub">Includes your voice transcript and assistant reply when provided.</div>',
        unsafe_allow_html=True,
    )
    symptoms = get_symptoms(limit=100)
    if symptoms:
        symptom_df = pd.DataFrame(symptoms)
        preferred = [
            "timestamp",
            "fatigue",
            "joint_pain",
            "skin_symptoms",
            "transcript",
            "assistant_reply",
            "notes",
        ]
        cols_order = [c for c in preferred if c in symptom_df.columns] + [
            c for c in symptom_df.columns if c not in preferred
        ]
        st.dataframe(symptom_df[cols_order], use_container_width=True, hide_index=True)
    else:
        st.info("No symptom records have been saved yet.")

st.markdown(
    """
    <div style="
        margin-top:1rem;
        padding:0.5rem 0.2rem;
        color:#64748b;
        font-size:0.86rem;
    ">
        <strong>Lupus Guard</strong>
        · Software prototype
        · Arduino live and labelled demo data
        · For monitoring and awareness only, not medical diagnosis.
    </div>
    """,
    unsafe_allow_html=True,
)
