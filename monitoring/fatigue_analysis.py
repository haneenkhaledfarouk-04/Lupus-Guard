
from datetime import datetime
from statistics import mean


def _get_value(record, *keys, default=None):
    """Read a value using either database or dashboard column names."""
    for key in keys:
        if key in record and record[key] is not None:
            return record[key]
    return default


def analyze_fatigue(symptoms):
    """
    Summarize manually reported fatigue scores.
    Scores are user-reported, not medically measured.
    """
    if not symptoms:
        return {
            "average_fatigue": None,
            "latest_fatigue": None,
            "trend": "Insufficient data",
            "message": "Record symptoms to begin tracking fatigue."
        }

    scores = []

    for entry in symptoms:
        score = _get_value(entry, "fatigue", "Fatigue")
        if score is not None:
            score = float(score)
            if 0 <= score <= 10:
                scores.append(score)

    if not scores:
        return {
            "average_fatigue": None,
            "latest_fatigue": None,
            "trend": "Insufficient data",
            "message": "No valid fatigue scores are available."
        }

    average_score = round(mean(scores), 1)
    latest_score = scores[-1]

    if len(scores) < 2:
        trend = "Not enough entries"
        message = "Continue recording fatigue to identify a trend."
    else:
        previous_average = mean(scores[:-1])

        if latest_score >= previous_average + 1:
            trend = "Increasing"
            message = "Your latest reported fatigue is higher than previous entries."
        elif latest_score <= previous_average - 1:
            trend = "Decreasing"
            message = "Your latest reported fatigue is lower than previous entries."
        else:
            trend = "Relatively stable"
            message = "Your reported fatigue is relatively stable."

    return {
        "average_fatigue": average_score,
        "latest_fatigue": latest_score,
        "trend": trend,
        "message": message
    }


def analyze_activity_patterns(readings):
    """
    Summarize recorded activity and identify low-activity readings.

    Low activity does NOT prove that a person was asleep.
    Actual sleep tracking requires suitable overnight data
    and additional validation.
    """
    if not readings:
        return {
            "average_activity": None,
            "low_activity_readings": 0,
            "total_readings": 0,
            "message": "No activity readings are available."
        }

    activities = []

    for reading in readings:
        value = _get_value(reading, "activity", "Activity")
        if value is not None:
            try:
                value = float(value)
                if value >= 0:
                    activities.append(value)
            except (ValueError, TypeError):
                continue

    if not activities:
        return {
            "average_activity": None,
            "low_activity_readings": 0,
            "total_readings": 0,
            "message": "No valid activity readings are available."
        }

    average_activity = round(mean(activities), 1)

    # A zero reading is treated as inactivity, not confirmed sleep.
    low_activity = sum(1 for value in activities if value == 0)

    return {
        "average_activity": average_activity,
        "low_activity_readings": low_activity,
        "total_readings": len(activities),
        "message": (
            "Low-activity periods may represent rest or inactivity. "
            "They cannot confirm sleep."
        )
    }
