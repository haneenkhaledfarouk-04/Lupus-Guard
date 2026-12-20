from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from backend.database.db import get_all_settings, get_medication_logs, get_readings, get_symptoms, initialize_database, initialize_medication_tables, set_setting
from monitoring.insights import build_daily_insights, build_report_html, correlation_summary, dataframe_to_csv_bytes

st.set_page_config(page_title="Insights | Lupus Guard", page_icon="LG", layout="wide")
initialize_database()
initialize_medication_tables()

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"]  { font-family: 'Manrope', sans-serif; }
.stApp { background: linear-gradient(180deg, #f7fbff 0%, #eef4f8 100%); }
.block-container { padding-top: 1.6rem; max-width: 1400px; }
.hero { padding: 1.4rem 1.6rem; border-radius: 22px; background: linear-gradient(135deg, #134e4a 0%, #0f766e 45%, #0891b2 100%); color: white; box-shadow: 0 18px 40px rgba(15,118,110,0.18); margin-bottom: 1.2rem; }
.hero h1 { margin:0; font-size:2rem; font-weight:800; color:white; } .hero p { margin:0.35rem 0 0 0; color: rgba(236,254,255,0.92); }
.card { background: rgba(255,255,255,0.9); border: 1px solid rgba(148,163,184,0.18); border-radius: 18px; padding: 1rem 1.1rem; box-shadow: 0 8px 24px rgba(15,23,42,0.04); margin-bottom: 0.9rem; }
.section-title { font-size: 1.2rem; font-weight: 800; color: #134e4a; margin: 0.2rem 0 0.2rem 0; }
.section-sub { color: #64748b; margin-bottom: 0.8rem; font-size: 0.95rem; }
</style>
""", unsafe_allow_html=True)

st.markdown("""<div class="hero"><h1>Insights & trends</h1><p>See how symptoms relate to UV, heart signals, activity, and medication adherence. Awareness only, not diagnosis.</p></div>""", unsafe_allow_html=True)

settings = get_all_settings()
readings = get_readings(limit=5000)
symptoms = get_symptoms(limit=1000)
med_logs = get_medication_logs(limit=1000)
daily = build_daily_insights(readings, symptoms, med_logs)

if daily.empty:
    st.info("Not enough data yet. Add symptom entries, refresh readings, or log medications to see insights.")
    st.stop()

daily = daily.copy()
daily["day"] = pd.to_datetime(daily["day"])

c1, c2, c3, c4 = st.columns(4)
recent = daily.tail(14)
avg_sym = recent["symptom_total"].dropna().mean() if "symptom_total" in recent else None
avg_uv = recent["uv_index"].dropna().mean() if "uv_index" in recent else None
avg_hrv = recent["hrv"].dropna().mean() if "hrv" in recent else None
adherence = recent["adherence_pct"].dropna().mean() if "adherence_pct" in recent else None
c1.metric("Avg symptom burden (14d)", f"{avg_sym:.1f}" if pd.notna(avg_sym) else "n/a")
c2.metric("Avg UV (14d)", f"{avg_uv:.1f}" if pd.notna(avg_uv) else "n/a")
c3.metric("Avg HRV (14d)", f"{avg_hrv:.1f} ms" if pd.notna(avg_hrv) else "n/a")
c4.metric("Avg adherence (14d)", f"{adherence:.0f}%" if pd.notna(adherence) else "n/a")

st.markdown('<div class="card">', unsafe_allow_html=True)
st.markdown('<div class="section-title">Daily trends</div>', unsafe_allow_html=True)
st.markdown('<div class="section-sub">Compare symptom burden with a selected signal over time.</div>', unsafe_allow_html=True)
signal_options = {
    "UV exposure": ("uv_index", "#f59e0b"),
    "HRV": ("hrv", "#0891b2"),
    "Heart rate": ("heart_rate", "#ef4444"),
    "Skin temperature": ("skin_temperature", "#7c3aed"),
    "Activity": ("activity", "#2563eb"),
    "Medication adherence (%)": ("adherence_pct", "#16a34a"),
}
label = st.selectbox("Compare symptoms with", list(signal_options.keys()))
col, color = signal_options[label]
fig = go.Figure()
if "symptom_total" in daily:
    fig.add_trace(go.Scatter(x=daily["day"], y=daily["symptom_total"], mode="lines+markers", name="Symptom total", line=dict(color="#0f766e", width=3)))
if col in daily:
    fig.add_trace(go.Scatter(x=daily["day"], y=daily[col], mode="lines+markers", name=label, yaxis="y2", line=dict(color=color, width=2)))
fig.update_layout(
    height=380, template="plotly_white", margin=dict(l=20, r=20, t=20, b=20),
    xaxis=dict(title="Day"),
    yaxis=dict(title="Symptom total (0-30)"),
    yaxis2=dict(title=label, overlaying="y", side="right"),
    legend=dict(orientation="h"),
)
st.plotly_chart(fig, use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)

left, right = st.columns([1.1, 1])
with left:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Relationships (simple correlations)</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Based on daily averages. Correlation is not causation.</div>', unsafe_allow_html=True)
    corr = correlation_summary(daily)
    if corr.empty:
        st.info("Need a few more days with both symptoms and signals to calculate relationships.")
    else:
        st.dataframe(corr, use_container_width=True, hide_index=True)
    st.markdown('</div>', unsafe_allow_html=True)

with right:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Care actions & alerts</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Configure the thresholds used for monitoring alerts and medication reminder timing.</div>', unsafe_allow_html=True)
    with st.form("settings_form"):
        hr_high = st.number_input("High heart rate alert (BPM)", 60, 180, int(float(settings.get("hr_high", 100))))
        uv_high = st.number_input("High UV alert (index)", 1, 15, int(float(settings.get("uv_high", 6))))
        uv_mod = st.number_input("Moderate UV note (index)", 1, 15, int(float(settings.get("uv_moderate", 3))))
        temp_delta = st.number_input("Temp rise above baseline (°C)", 0.1, 3.0, float(settings.get("temp_delta", 0.8)), step=0.1)
        hrv_ratio = st.number_input("HRV drop ratio vs baseline", 0.4, 1.0, float(settings.get("hrv_drop_ratio", 0.75)), step=0.05)
        reminder_window = st.number_input("Reminder window (minutes)", 5, 240, int(float(settings.get("reminder_window_minutes", 60))))
        if st.form_submit_button("Save settings", use_container_width=True):
            set_setting("hr_high", hr_high)
            set_setting("uv_high", uv_high)
            set_setting("uv_moderate", uv_mod)
            set_setting("temp_delta", temp_delta)
            set_setting("hrv_drop_ratio", hrv_ratio)
            set_setting("reminder_window_minutes", reminder_window)
            st.success("Settings saved. Alerts will use these values.")
    st.markdown('</div>', unsafe_allow_html=True)

st.markdown('<div class="card">', unsafe_allow_html=True)
st.markdown('<div class="section-title">Export (doctor-ready)</div>', unsafe_allow_html=True)
st.markdown('<div class="section-sub">Download a simple report or CSV files to share.</div>', unsafe_allow_html=True)
report_html = build_report_html(daily, readings, symptoms, med_logs, settings)
d1, d2, d3, d4 = st.columns(4)
d1.download_button("Download report (HTML)", report_html.encode("utf-8"), file_name="lupus_guard_report.html", mime="text/html", use_container_width=True)
d2.download_button("Symptoms CSV", dataframe_to_csv_bytes(pd.DataFrame(symptoms)), file_name="symptoms.csv", mime="text/csv", use_container_width=True)
d3.download_button("Readings CSV", dataframe_to_csv_bytes(pd.DataFrame(readings)), file_name="readings.csv", mime="text/csv", use_container_width=True)
d4.download_button("Medication log CSV", dataframe_to_csv_bytes(pd.DataFrame(med_logs)), file_name="medication_log.csv", mime="text/csv", use_container_width=True)
st.caption("Tip: open the HTML report in a browser and print to PDF.")
st.markdown('</div>', unsafe_allow_html=True)

st.markdown('<div class="card">', unsafe_allow_html=True)
st.markdown('<div class="section-title">Daily summary table</div>', unsafe_allow_html=True)
show = daily.sort_values("day", ascending=False).head(30).copy()
show["day"] = show["day"].dt.date
st.dataframe(show, use_container_width=True, hide_index=True)
st.markdown('</div>', unsafe_allow_html=True)
