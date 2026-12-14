
from datetime import datetime


def evaluate_reading(reading, baseline=None):
    """
    Analyze a sensor reading and return explainable monitoring alerts.

    All thresholds are configurable prototype values.
    They are not medical diagnostic thresholds.
    """

    alerts = []
    observations = []

    baseline = baseline or {}

    heart_rate = float(reading.get("Heart Rate", 0))
    hrv = float(reading.get("HRV", 0))
    temperature = float(reading.get("Temperature", 0))
    uv = float(reading.get("UV", 0))
    activity = int(reading.get("Activity", 0))

    # 1. Validate incoming measurements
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

    # Stop clinical-style interpretation of invalid measurements
    if any(a["category"] == "Data quality" for a in alerts):
        return {
            "timestamp": datetime.now().isoformat(),
            "status": "Data quality issue",
            "alerts": alerts,
            "observations": observations
        }

    # 2. Heart rate monitoring
    if heart_rate > 100:
        alerts.append({
            "category": "Heart rate",
            "level": "review",
            "message": "Heart rate is above the prototype monitoring threshold."
        })

    # 3. HRV baseline comparison
    baseline_hrv = baseline.get("HRV")

    if baseline_hrv is not None and baseline_hrv > 0:
        if hrv < baseline_hrv * 0.75:
            alerts.append({
                "category": "HRV",
                "level": "review",
                "message": "HRV is substantially below the recorded personal baseline."
            })

    # 4. Skin temperature baseline comparison
    baseline_temp = baseline.get("Temperature")

    if baseline_temp is not None:
        if temperature > baseline_temp + 0.8:
            alerts.append({
                "category": "Temperature",
                "level": "review",
                "message": "Skin temperature is elevated compared with the recorded baseline."
            })

    # 5. UV exposure monitoring
    if uv >= 6:
        alerts.append({
            "category": "UV exposure",
            "level": "warning",
            "message": "High UV index. Take appropriate sun-protection precautions."
        })
    elif uv >= 3:
        observations.append(
            "Moderate UV exposure. Sun protection is recommended."
        )

    # 6. Activity monitoring
    if activity == 0:
        observations.append(
            "No activity recorded in this simulated measurement."
        )

    # 7. Overall status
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
    """
    Evaluate self-reported symptom severity.

    This is a symptom awareness tool, not a flare diagnosis.
    """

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
            alerts.append(
                f"{symptom} severity is high ({score}/10)."
            )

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
