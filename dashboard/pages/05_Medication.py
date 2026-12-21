import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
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

st.set_page_config(
    page_title="Medication | Lupus Guard",
    page_icon="LG",
    layout="wide"
)

initialize_database()
initialize_medication_tables()

st.title("Medication Management")
st.caption("Keep track of prescribed medications and recorded doses.")

# Add medication
st.subheader("Add a medication")

with st.form("medication_form"):
    name = st.text_input("Medication name")
    dosage = st.text_input("Dosage")
    frequency = st.selectbox(
        "Frequency",
        [
            "Once daily",
            "Twice daily",
            "Three times daily",
            "Weekly",
            "As prescribed",
            "Other"
        ]
    )
    notes = st.text_area("Additional notes")

    submitted = st.form_submit_button("Add medication")

    if submitted:
        if name.strip():
            add_medication(name.strip(), dosage, frequency, notes)
            st.success("Medication added.")
            st.rerun()
        else:
            st.error("Please enter a medication name.")

st.divider()

# Current medications
st.subheader("Your medications")

medications = get_medications()

if medications:
    for medication in medications:
        with st.container(border=True):
            st.write(f"**{medication['name']}**")
            st.write(f"Dosage: {medication['dosage'] or 'Not specified'}")
            st.write(f"Frequency: {medication['frequency'] or 'Not specified'}")

            if medication["notes"]:
                st.caption(medication["notes"])

            col1, col2 = st.columns(2)

            with col1:
                if st.button(
                    "Record dose taken",
                    key=f"taken_{medication['id']}"
                ):
                    log_medication(medication["id"], "Taken")
                    st.success("Dose recorded.")
                    st.rerun()

            with col2:
                if st.button(
                    "Record missed dose",
                    key=f"missed_{medication['id']}"
                ):
                    log_medication(medication["id"], "Missed")
                    st.info("Missed dose recorded.")
                    st.rerun()
else:
    st.info("No medications added yet.")

st.divider()

# Medication history
st.subheader("Medication history")

logs = get_medication_logs()

if logs:
    st.dataframe(
        pd.DataFrame(logs),
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No medication doses have been recorded.")
