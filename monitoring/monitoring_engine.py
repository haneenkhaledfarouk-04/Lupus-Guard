
from datetime import datetime


def _f(settings, key, default):
    try:
        return float((settings or {}).get(key, default))
    except (TypeError, ValueError):
        return float(default)


def evaluate_reading(reading, baseline=None, settings=None):
    """
    Analyze a sensor reading and return explainable monitoring alerts.
    Thresholds are configurable prototype values, not medical diagnosis thresholds.
    """
    alerts = []
    observations = []
    baseline = baseline or {}
    settings = settings or {}

    hr_high = _f(settings, "hr_high", 100)
    uv_high = _f(settings, "uv_high", 6)
    uv_moderate = _f(settings, "uv_moderate", 3)
    temp_delta = _f(settings, "temp_delta", 0.8)
    hrv_drop_ratio = _f(settings, "hrv_drop_ratio", 0.75)

    heart_rate = float(reading.get("Heart Rate", 0))
    hrv = float(reading.get("HRV", 0))
    temperature = float(reading.get("Temperature", 0))
    uv = float(reading.get("UV", 0))
    activity = int(reading.get("Activity", 0))

    if not 30 <= heart_rate <= 220:
        alerts.append({
            "category": "Data quality",
            "level": "warning",
            "message": "Heart rate reading is outside the configured valid range."
        })

    if not 0 <= hrv <= 250:
        alerts.append({
            "category": "Data quality",
            "level": "warning",
            "message": "HRV reading is outside the configured valid range."
        })

    if not 20 <= temperature <= 45:
        alerts.append({
            "category": "Data quality",
            "level": "warning",
            "message": "Skin temperature reading is outside the configured valid range."
        })

    if not 0 <= uv <= 20:
        alerts.append({
            "category": "Data quality",
            "level": "warning",
            "message": "UV reading is outside the configured valid range."
        })

    if activity < 0:
        alerts.append({
            "category": "Data quality",
            "level": "warning",
            "message": "Activity reading cannot be negative."
        })

    if any(a["category"] == "Data quality" for a in alerts):
        return {
            "timestamp": datetime.now().isoformat(),
            "status": "Data quality issue",
            "alerts": alerts,
            "observations": observations
        }

    if heart_rate > hr_high:
        alerts.append({
            "category": "Heart rate",
            "level": "review",
            "message": f"Heart rate is above your configured threshold ({hr_high:.0f} BPM)."
        })

    baseline_hrv = baseline.get("HRV")
    if baseline_hrv is not None and baseline_hrv > 0 and hrv < baseline_hrv * hrv_drop_ratio:
        alerts.append({
            "category": "HRV",
            "level": "review",
            "message": "HRV is substantially below the recorded personal baseline."
        })

    baseline_temp = baseline.get("Temperature")
    if baseline_temp is not None and temperature > baseline_temp + temp_delta:
        alerts.append({
            "category": "Temperature",
            "level": "review",
            "message": "Skin temperature is elevated compared with the recorded baseline."
        })

    if uv >= uv_high:
        alerts.append({
            "category": "UV exposure",
            "level": "warning",
            "message": f"High UV index (>= {uv_high:.0f}). Take appropriate sun-protection precautions."
        })
    elif uv >= uv_moderate:
        observations.append("Moderate UV exposure. Sun protection is recommended.")

    if activity == 0:
        observations.append("No activity recorded in this simulated measurement.")

    if any(a["level"] == "warning" for a in alerts):
        status = "Attention"
    elif alerts:
        status = "Review"
    else:
        status = "No unusual signals detected"

    return {
        "timestamp": datetime.now().isoformat(),
        "status": status,
        "alerts": alerts,
        "observations": observations
    }


def evaluate_symptoms(fatigue, joint_pain, skin_symptoms):
    """Evaluate self-reported symptom severity. Awareness only, not diagnosis."""
    scores = {
        "Fatigue": int(fatigue),
        "Joint pain": int(joint_pain),
        "Skin symptoms": int(skin_symptoms)
    }

    alerts = []

    for symptom, score in scores.items():
        if not 0 <= score <= 10:
            raise ValueError(f"{symptom} score must be between 0 and 10.")

        if score >= 7:
            alerts.append(f"{symptom} severity is high ({score}/10).")

    high_symptoms = sum(score >= 7 for score in scores.values())

    if high_symptoms >= 2:
        status = "Multiple symptoms need review"
    elif high_symptoms == 1:
        status = "One symptom needs review"
    else:
        status = "No high symptom scores reported"

    return {
        "scores": scores,
        "status": status,
        "alerts": alerts,
        "total_score": sum(scores.values())
    }
