from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st

from backend.database.db import (
    add_medication,
    get_medication_logs,
    get_medications,
    initialize_database,
    initialize_medication_tables,
    log_medication,
)

st.set_page_config(page_title="Medication | Lupus Guard", page_icon="LG", layout="wide")
initialize_database()
initialize_medication_tables()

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
    .card {
        background: rgba(255,255,255,0.88);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 18px; padding: 1rem 1.1rem;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.04); margin-bottom: 0.8rem;
    }
    .section-title { font-size: 1.2rem; font-weight: 800; color: #134e4a; margin: 0.2rem 0 0.2rem 0; }
    .section-sub { color: #64748b; margin-bottom: 0.8rem; font-size: 0.95rem; }
    .med-name { font-size: 1.05rem; font-weight: 800; color: #0f172a; margin-bottom: 0.2rem; }
    .med-meta { color: #475569; font-size: 0.92rem; margin: 0.1rem 0; }
    div.stButton > button {
        border-radius: 12px; font-weight: 700;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
        <h1>Medication management</h1>
        <p>Keep track of prescribed medications and recorded doses.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

left, right = st.columns([0.95, 1.35], gap="large")

with left:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Add a medication</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Save the medicines you take so you can log doses quickly.</div>', unsafe_allow_html=True)
    with st.form("medication_form", clear_on_submit=True):
        name = st.text_input("Medication name", placeholder="e.g. Hydroxychloroquine")
        dosage = st.text_input("Dosage", placeholder="e.g. 200 mg")
        frequency = st.selectbox(
            "Frequency",
            ["Once daily", "Twice daily", "Three times daily", "Weekly", "As prescribed", "Other"],
        )
        notes = st.text_area("Additional notes", placeholder="Instructions or reminders...")
        submitted = st.form_submit_button("Add medication", use_container_width=True)
        if submitted:
            if name.strip():
                add_medication(name.strip(), dosage.strip(), frequency, notes.strip())
                st.success("Medication added.")
                st.rerun()
            else:
                st.error("Please enter a medication name.")
    st.markdown('</div>', unsafe_allow_html=True)

with right:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Your medications</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Record when a dose is taken or missed.</div>', unsafe_allow_html=True)
    medications = get_medications()
    if medications:
        for medication in medications:
            st.markdown(
                f"""
                <div style="padding:0.8rem 0; border-bottom:1px solid #e2e8f0;">
                    <div class="med-name">{medication['name']}</div>
                    <div class="med-meta"><strong>Dosage:</strong> {medication.get('dosage') or 'Not specified'}</div>
                    <div class="med-meta"><strong>Frequency:</strong> {medication.get('frequency') or 'Not specified'}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if medication.get("notes"):
                st.caption(medication["notes"])
            c1, c2 = st.columns(2)
            with c1:
                if st.button("Record dose taken", key=f"taken_{medication['id']}", use_container_width=True):
                    log_medication(medication["id"], "Taken")
                    st.success("Dose recorded.")
                    st.rerun()
            with c2:
                if st.button("Record missed dose", key=f"missed_{medication['id']}", use_container_width=True):
                    log_medication(medication["id"], "Missed")
                    st.info("Missed dose recorded.")
                    st.rerun()
            st.write("")
    else:
        st.info("No medications added yet.")
    st.markdown('</div>', unsafe_allow_html=True)

st.markdown('<div class="card">', unsafe_allow_html=True)
st.markdown('<div class="section-title">Medication history</div>', unsafe_allow_html=True)
st.markdown('<div class="section-sub">A log of doses you recorded.</div>', unsafe_allow_html=True)
logs = get_medication_logs()
if logs:
    st.dataframe(pd.DataFrame(logs), use_container_width=True, hide_index=True)
else:
    st.info("No medication doses have been recorded.")
st.markdown('</div>', unsafe_allow_html=True)

