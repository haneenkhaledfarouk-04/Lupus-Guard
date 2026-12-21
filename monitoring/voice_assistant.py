import re

SYMPTOM_PATTERNS = {
    "fatigue": ["fatigue", "fatigued", "tired", "exhausted", "weakness", "weak", "low energy"],
    "joint_pain": ["joint pain", "joint", "joints", "knee pain", "knees hurt", "hands hurt", "stiff", "swollen joints", "arthritis"],
    "skin_symptoms": ["rash", "skin", "itch", "itchy", "redness", "photosensitive", "sun sensitivity", "sores"],
}

URGENT_PHRASES = [
    "chest pain",
    "shortness of breath",
    "can't breathe",
    "cannot breathe",
    "fainting",
    "fainted",
    "confused",
    "severe headache",
    "numbness",
    "weakness on one side",
    "stroke",
    "suicidal",
]

SEVERITY_WORDS = {
    9: ["worst", "extremely", "unbearable", "severe", "emergency"],
    7: ["very", "really", "bad", "strong", "high"],
    5: ["moderate", "quite", "noticeable", "painful"],
    3: ["mild", "slight", "a little", "little", "some"],
}


def _window_score(prefix: str, suffix: str, default: int) -> int:
    lowered_prefix = prefix.lower()
    lowered_suffix = suffix.lower()
    if re.search(r"\b(no|not|without|none|zero)\b(?:\s+\w+){0,2}\s*$", lowered_prefix):
        return 0
    combined = f"{lowered_prefix} {lowered_suffix}"
    numeric = re.search(r"(\d{1,2})\s*(?:/|out of)\s*10", combined)
    if numeric:
        return max(0, min(10, int(numeric.group(1))))
    for score, words in SEVERITY_WORDS.items():
        if any(word in combined for word in words):
            return score
    return default


def extract_symptom_scores(transcript: str) -> dict:
    text = str(transcript or "")
    lowered = text.lower()
    scores = {}
    matched = []
    defaults = {"fatigue": 4, "joint_pain": 5, "skin_symptoms": 4}
    for symptom, keywords in SYMPTOM_PATTERNS.items():
        found = []
        for keyword in keywords:
            for match in re.finditer(re.escape(keyword), lowered):
                prefix = lowered[max(0, match.start() - 25):match.start()]
                suffix = lowered[match.end():min(len(lowered), match.end() + 35)]
                found.append(_window_score(prefix, suffix, defaults[symptom]))
        if found:
            scores[symptom] = max(found)
            matched.append(symptom)
        else:
            scores[symptom] = 0
    urgent = any(phrase in lowered for phrase in URGENT_PHRASES)
    return {"scores": scores, "matched": matched, "urgent": urgent}


def generate_recommendation(
    transcript: str = "",
    symptom_scores: dict | None = None,
    latest: dict | None = None,
    monitoring_result: dict | None = None,
    due_meds: list | None = None,
) -> dict:
    extraction = extract_symptom_scores(transcript)
    scores = dict(extraction["scores"])
    if symptom_scores:
        for key in scores:
            scores[key] = int(symptom_scores.get(key, 0) or 0)
    urgent = extraction["urgent"] or any(score >= 9 for score in scores.values())
    recommendations = []

    if urgent:
        recommendations.insert(0, "If you have chest pain, trouble breathing, fainting, confusion, or weakness on one side, seek urgent medical care now.")

    for symptom, label, advice in [
        ("joint_pain", "joint pain", "Rest the affected joints, avoid heavy activity, and log the flair for your clinician."),
        ("fatigue", "fatigue", "Prioritize rest, hydrate, and keep your symptom log so patterns are easier to review."),
        ("skin_symptoms", "skin symptoms", "Use sun protection and avoid direct UV exposure; ask a clinician about new or worsening rashes."),
    ]:
        if scores.get(symptom, 0) >= 7:
            recommendations.append(f"Your {label} sounds significant ({scores[symptom]}/10): {advice}")

    alerts = monitoring_result.get("alerts", []) if monitoring_result else []
    alert_advice = {
        "UV exposure": "High UV detected: use SPF, protective clothing, and limit direct sun exposure.",
        "Heart rate": "Heart rate is above your threshold: pause activity, rest, and recheck the reading.",
        "HRV": "HRV is below your baseline: consider rest and hydration today.",
        "Temperature": "Temperature is above baseline: monitor how you feel and log any new symptoms.",
    }
    for alert in alerts:
        advice = alert_advice.get(alert.get("category"))
        if advice and advice not in recommendations:
            recommendations.append(advice)

    if due_meds:
        names = ", ".join(item.get("name", "medication") for item in due_meds[:3])
        recommendations.append(f"Medication reminders due: {names}. Take them only as prescribed.")

    if not recommendations:
        recommendations.append("Continue logging how you feel and your sensor readings. Watch for changes and follow your clinician's plan.")

    if any(value > 0 for value in scores.values()):
        summary = f"You reported fatigue {scores['fatigue']}/10, joint pain {scores['joint_pain']}/10, and skin symptoms {scores['skin_symptoms']}/10."
    else:
        summary = "I do not have a clear symptom score from your report yet. You can edit the transcript or use the sliders."

    if latest:
        summary += f" Your latest reading is {float(latest.get('Heart Rate', 0)):.0f} BPM with HRV {float(latest.get('HRV', 0)):.0f} ms."

    return {
        "summary": summary,
        "recommendations": recommendations,
        "urgency": "urgent" if urgent else "routine",
        "safety_note": "This is monitoring guidance for awareness only, not a diagnosis or a substitute for medical care.",
        "scores": scores,
    }


def format_reply(reply: dict) -> str:
    parts = [reply.get("summary", "")]
    parts.extend(f"- {item}" for item in reply.get("recommendations", []))
    parts.append(reply.get("safety_note", ""))
    return "\n".join(part for part in parts if part)
