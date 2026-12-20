from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st

from backend.database.db import (
    add_medication,
    get_adherence_stats,
    get_due_medications,
    get_medication_logs,
    get_medications,
    get_all_settings,
    initialize_database,
    initialize_medication_tables,
    log_medication,
    set_medication_active,
    update_medication_reminder,
)

st.set_page_config(page_title="Medication | Lupus Guard", page_icon="LG", layout="wide")
initialize_database()
initialize_medication_tables()
settings = get_all_settings()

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
    .hero {
        padding: 1.4rem 1.6rem; border-radius: 22px;
        background: linear-gradient(135deg, #134e4a 0%, #0f766e 45%, #0891b2 100%);
        color: white; box-shadow: 0 18px 40px rgba(15, 118, 110, 0.18); margin-bottom: 1.2rem;
    }
    .hero h1 { margin:0; font-size:2rem; font-weight:800; color:white; }
    .hero p { margin:0.35rem 0 0 0; color: rgba(236,254,255,0.92); }
    .card { background: rgba(255,255,255,0.88); border: 1px solid rgba(148, 163, 184, 0.18); border-radius: 18px; padding: 1rem 1.1rem; box-shadow: 0 8px 24px rgba(15, 23, 42, 0.04); margin-bottom: 0.8rem; }
    .section-title { font-size: 1.2rem; font-weight: 800; color: #134e4a; margin: 0.2rem 0 0.2rem 0; }
    .section-sub { color: #64748b; margin-bottom: 0.8rem; font-size: 0.95rem; }
    .med-name { font-size: 1.05rem; font-weight: 800; color: #0f172a; margin-bottom: 0.2rem; }
    .med-meta { color: #475569; font-size: 0.92rem; margin: 0.1rem 0; }
    .pill { display:inline-block; padding:0.2rem 0.6rem; border-radius:999px; background:#ecfeff; color:#0f766e; font-size:0.8rem; font-weight:700; }
    div.stButton > button { border-radius: 12px; font-weight: 700; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown("""<div class="hero"><h1>Medication management</h1><p>Track medications, get reminders, and monitor adherence.</p></div>""", unsafe_allow_html=True)

window = int(float(settings.get("reminder_window_minutes", 60)))
due = get_due_medications(window_minutes=window)
if due:
    st.warning("Due now/soon: " + ", ".join([f"{m['name']} ({m.get('due_at','')})" for m in due]))

left, right = st.columns([0.95, 1.35], gap="large")

with left:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Add a medication</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Save medicines and optional reminder times.</div>', unsafe_allow_html=True)
    with st.form("medication_form", clear_on_submit=True):
        name = st.text_input("Medication name", placeholder="e.g. Hydroxychloroquine")
        dosage = st.text_input("Dosage", placeholder="e.g. 200 mg")
        frequency = st.selectbox("Frequency", ["Once daily", "Twice daily", "Three times daily", "Weekly", "As prescribed", "Other"])
        reminder_enabled = st.checkbox("Enable daily reminder")
        from datetime import time as dtime
        reminder_time = st.time_input("Reminder time", value=dtime(8,0), step=300)
        notes = st.text_area("Additional notes", placeholder="Instructions or reminders...")
        submitted = st.form_submit_button("Add medication", use_container_width=True)
        if submitted:
            if name.strip():
                rt = reminder_time.strftime("%H:%M") if reminder_enabled else ""
                add_medication(name.strip(), dosage.strip(), frequency, notes.strip(), reminder_time=rt, reminders_enabled=reminder_enabled)
                st.success("Medication added.")
                st.rerun()
            else:
                st.error("Please enter a medication name.")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Adherence (last 7 days)</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">How consistently doses were recorded as taken.</div>', unsafe_allow_html=True)
    stats = get_adherence_stats(days=7)
    if stats:
        adf = pd.DataFrame(stats)
        display = adf[["name", "taken_count", "missed_count", "adherence_pct"]].rename(columns={
            "name": "Medication", "taken_count": "Taken", "missed_count": "Missed", "adherence_pct": "Adherence %"
        })
        st.dataframe(display, use_container_width=True, hide_index=True)
        valid = adf["adherence_pct"].dropna()
        if not valid.empty:
            st.metric("Overall adherence", f"{valid.mean():.0f}%")
    else:
        st.info("No active medications to track yet.")
    st.markdown('</div>', unsafe_allow_html=True)

with right:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Your medications</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Record doses and manage reminders.</div>', unsafe_allow_html=True)
    medications = get_medications(include_inactive=False)
    if medications:
        for medication in medications:
            st.markdown(
                f"""<div style="padding:0.8rem 0; border-bottom:1px solid #e2e8f0;">
                    <div class="med-name">{medication['name']}</div>
                    <div class="med-meta"><strong>Dosage:</strong> {medication.get('dosage') or 'Not specified'} &nbsp; <strong>Frequency:</strong> {medication.get('frequency') or 'Not specified'}</div>
                    <div class="med-meta"><strong>Reminder:</strong> {(medication.get('reminder_time') or 'Off') if medication.get('reminders_enabled') else 'Off'}</div>
                </div>""",
                unsafe_allow_html=True,
            )
            if medication.get("notes"):
                st.caption(medication["notes"])
            c1, c2, c3 = st.columns(3)
            with c1:
                if st.button("Taken", key=f"taken_{medication['id']}", use_container_width=True):
                    log_medication(medication["id"], "Taken")
                    st.success("Dose recorded.")
                    st.rerun()
            with c2:
                if st.button("Missed", key=f"missed_{medication['id']}", use_container_width=True):
                    log_medication(medication["id"], "Missed")
                    st.info("Missed dose recorded.")
                    st.rerun()
            with c3:
                if st.button("Archive", key=f"arch_{medication['id']}", use_container_width=True):
                    set_medication_active(medication["id"], False)
                    st.rerun()
            with st.expander("Edit reminder"):
                en = st.checkbox("Reminder enabled", value=bool(medication.get("reminders_enabled")), key=f"en_{medication['id']}")
                default_t = None
                if medication.get("reminder_time"):
                    try:
                        h, m = [int(x) for x in str(medication["reminder_time"]).split(":")[:2]]
                        from datetime import time as dtime
                        default_t = dtime(hour=h, minute=m)
                    except Exception:
                        default_t = None
                from datetime import time as dtime
                t = st.time_input("Time", value=default_t or dtime(8,0), key=f"time_{medication['id']}")
                if st.button("Save reminder", key=f"saver_{medication['id']}"):
                    update_medication_reminder(medication["id"], t.strftime("%H:%M") if (en and t) else "", en)
                    st.success("Reminder updated.")
                    st.rerun()
    else:
        st.info("No medications added yet.")
    st.markdown('</div>', unsafe_allow_html=True)

st.markdown('<div class="card">', unsafe_allow_html=True)
st.markdown('<div class="section-title">Medication history</div>', unsafe_allow_html=True)
st.markdown('<div class="section-sub">A log of doses you recorded.</div>', unsafe_allow_html=True)
logs = get_medication_logs(limit=200)
if logs:
    st.dataframe(pd.DataFrame(logs), use_container_width=True, hide_index=True)
else:
    st.info("No medication doses have been recorded.")
st.markdown('</div>', unsafe_allow_html=True)


