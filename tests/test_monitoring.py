
from monitoring.monitoring_engine import (
    evaluate_reading,
    evaluate_symptoms
)


def test_normal_reading():
    reading = {
        "Heart Rate": 75,
        "HRV": 50,
        "Temperature": 36.7,
        "UV": 2,
        "Activity": 2000
    }

    result = evaluate_reading(reading)

    assert result["status"] == "No unusual signals detected"


def test_high_uv():
    reading = {
        "Heart Rate": 75,
        "HRV": 50,
        "Temperature": 36.7,
        "UV": 8,
        "Activity": 2000
    }

    result = evaluate_reading(reading)

    assert any(
        alert["category"] == "UV exposure"
        for alert in result["alerts"]
    )


def test_personal_baseline():
    reading = {
        "Heart Rate": 75,
        "HRV": 25,
        "Temperature": 37.6,
        "UV": 2,
        "Activity": 2000
    }

    baseline = {
        "HRV": 50,
        "Temperature": 36.7
    }

    result = evaluate_reading(reading, baseline)

    categories = [
        alert["category"] for alert in result["alerts"]
    ]

    assert "HRV" in categories
    assert "Temperature" in categories


def test_symptom_evaluation():
    result = evaluate_symptoms(
        fatigue=8,
        joint_pain=9,
        skin_symptoms=2
    )

    assert result["status"] == "Multiple symptoms need review"
    assert result["total_score"] == 19


def test_invalid_sensor_reading():
    reading = {
        "Heart Rate": 500,
        "HRV": 50,
        "Temperature": 36.7,
        "UV": 2,
        "Activity": 2000
    }

    result = evaluate_reading(reading)

    assert result["status"] == "Data quality issue"


if __name__ == "__main__":
    test_normal_reading()
    test_high_uv()
    test_personal_baseline()
    test_symptom_evaluation()
    test_invalid_sensor_reading()

    print("All monitoring tests passed!")
