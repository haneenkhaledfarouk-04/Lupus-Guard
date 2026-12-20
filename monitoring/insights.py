from __future__ import annotations

import io
from datetime import datetime

import pandas as pd


def _to_day(series):
    return pd.to_datetime(series, errors="coerce").dt.date


def build_daily_insights(readings, symptoms, med_logs):
    """Aggregate readings/symptoms/med logs by day for trend & correlation views."""
    r = pd.DataFrame(readings)
    s = pd.DataFrame(symptoms)
    m = pd.DataFrame(med_logs)

    if not r.empty:
        r["day"] = _to_day(r["timestamp"])
        r = r.dropna(subset=["day"])
        daily_r = r.groupby("day", as_index=False).agg(
            heart_rate=("heart_rate", "mean"),
            hrv=("hrv", "mean"),
            skin_temperature=("skin_temperature", "mean"),
            uv_index=("uv_index", "mean"),
            activity=("activity", "mean"),
        )
    else:
        daily_r = pd.DataFrame(columns=["day", "heart_rate", "hrv", "skin_temperature", "uv_index", "activity"])

    if not s.empty:
        s["day"] = _to_day(s["timestamp"])
        s = s.dropna(subset=["day"])
        for col in ["fatigue", "joint_pain", "skin_symptoms"]:
            if col in s:
                s[col] = pd.to_numeric(s[col], errors="coerce")
        daily_s = s.groupby("day", as_index=False).agg(
            fatigue=("fatigue", "mean"),
            joint_pain=("joint_pain", "mean"),
            skin_symptoms=("skin_symptoms", "mean"),
            symptom_entries=("id", "count") if "id" in s.columns else ("fatigue", "size"),
        )
        daily_s["symptom_total"] = (
            daily_s[["fatigue", "joint_pain", "skin_symptoms"]].fillna(0).sum(axis=1)
        )
    else:
        daily_s = pd.DataFrame(columns=["day", "fatigue", "joint_pain", "skin_symptoms", "symptom_entries", "symptom_total"])

    if not m.empty:
        m["day"] = _to_day(m["taken_at"])
        m = m.dropna(subset=["day"])
        taken = m[m["status"] == "Taken"].groupby("day").size().rename("doses_taken")
        missed = m[m["status"] == "Missed"].groupby("day").size().rename("doses_missed")
        daily_m = pd.concat([taken, missed], axis=1).fillna(0).reset_index()
    else:
        daily_m = pd.DataFrame(columns=["day", "doses_taken", "doses_missed"])

    daily = daily_r.merge(daily_s, on="day", how="outer").merge(daily_m, on="day", how="outer")
    if daily.empty:
        return daily
    daily = daily.sort_values("day")
    for col in ["doses_taken", "doses_missed"]:
        if col in daily:
            daily[col] = daily[col].fillna(0)
    daily["adherence_pct"] = daily.apply(
        lambda row: round((row.get("doses_taken", 0) / (row.get("doses_taken", 0) + row.get("doses_missed", 0))) * 100, 1)
        if (row.get("doses_taken", 0) + row.get("doses_missed", 0)) > 0
        else None,
        axis=1,
    )
    return daily


def correlation_summary(daily):
    """Simple Pearson correlations between symptom burden and signals (awareness only)."""
    if daily is None or daily.empty:
        return pd.DataFrame(columns=["signal", "correlation", "note"])
    pairs = [
        ("uv_index", "UV exposure"),
        ("hrv", "HRV"),
        ("heart_rate", "Heart rate"),
        ("skin_temperature", "Skin temperature"),
        ("activity", "Activity"),
        ("adherence_pct", "Medication adherence"),
    ]
    rows = []
    for col, label in pairs:
        if col not in daily.columns or "symptom_total" not in daily.columns:
            continue
        subset = daily[["symptom_total", col]].dropna()
        if len(subset) < 3:
            continue
        corr = subset["symptom_total"].corr(subset[col])
        if pd.isna(corr):
            continue
        direction = "higher with higher symptoms" if corr > 0.15 else "lower with higher symptoms" if corr < -0.15 else "little clear relationship"
        rows.append({"Signal": label, "Correlation (r)": round(float(corr), 2), "What it suggests": direction})
    return pd.DataFrame(rows)


def build_report_html(daily, readings, symptoms, med_logs, settings):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    recent = daily.tail(14) if daily is not None and not daily.empty else pd.DataFrame()
    def tbl(df):
        return df.to_html(index=False, border=0) if df is not None and not df.empty else "<p>No data available.</p>"

    summary = {}
    if not recent.empty:
        if "symptom_total" in recent:
            summary["Avg symptom total (14d)"] = round(float(recent["symptom_total"].dropna().mean()), 2) if recent["symptom_total"].notna().any() else "n/a"
        if "uv_index" in recent:
            summary["Avg UV (14d)"] = round(float(recent["uv_index"].dropna().mean()), 2) if recent["uv_index"].notna().any() else "n/a"
        if "adherence_pct" in recent and recent["adherence_pct"].notna().any():
            summary["Avg adherence (14d)"] = f"{round(float(recent['adherence_pct'].dropna().mean()), 1)}%"

    corr = correlation_summary(daily)
    summary_rows = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in summary.items()) or "<tr><td>No summary yet.</td></tr>"

    return f"""<!doctype html><html><head><meta charset='utf-8'>
    <style>
    body{{font-family:Arial,sans-serif;margin:32px;color:#0f172a;}}
    h1{{color:#134e4a;}} h2{{color:#0f766e;margin-top:28px;}}
    table{{border-collapse:collapse;width:100%;margin:10px 0;font-size:13px;}}
    th,td{{border:1px solid #cbd5e1;padding:6px 8px;text-align:left;}}
    th{{background:#f0fdfa;}} .note{{color:#475569;font-size:13px;}}
    .box{{background:#f8fafc;border:1px solid #e2e8f0;padding:12px;border-radius:8px;}}
    </style></head><body>
    <h1>Lupus Guard - Health Report</h1>
    <p class="note">Generated: {now}. Prototype awareness report, not a medical diagnosis.</p>
    <h2>Summary</h2><div class="box"><table>{summary_rows}</table></div>
    <h2>Recent daily trends (last 14 days)</h2>{tbl(recent.round(2))}
    <h2>Symptom/signal relationships</h2>{tbl(corr)}
    <p class="note">Correlations are simple observational signals from your logged data; they do not prove cause.</p>
    <h2>Recent symptom entries</h2>{tbl(pd.DataFrame(symptoms).tail(20))}
    <h2>Recent medication log</h2>{tbl(pd.DataFrame(med_logs).tail(20))}
    <h2>Recent sensor readings</h2>{tbl(pd.DataFrame(readings).tail(20))}
    <h2>Alert settings used</h2><div class="box"><pre>{settings}</pre></div>
    </body></html>"""


def dataframe_to_csv_bytes(df):
    if df is None or df.empty:
        return b""
    return df.to_csv(index=False).encode("utf-8")
