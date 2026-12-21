from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import backend.database.db as db
from hardware.serial_reader import (
    parse_csv_text,
    parse_serial_line,
    reading_to_app_row,
    simulate_real_reading,
)
from monitoring.voice_assistant import (
    extract_symptom_scores,
    format_reply,
    generate_recommendation,
)


def test_parse_serial_line():
    row = parse_serial_line("2026-12-21T10:15:00,78,44.0,36.82,3.21,128,1")
    assert row is not None
    assert row["heart_rate"] == 78.0
    assert row["hrv"] == 44.0
    assert row["temperature"] == 36.82
    assert row["alert"] == 1


def test_header_is_ignored():
    assert parse_serial_line("timestamp,heart_rate,hrv,temperature_c,uv_index,activity,alert") is None


def test_parse_csv_text():
    text = "timestamp,heart_rate,hrv,temperature_c,uv_index,activity,alert\n2026-12-21T10:15:00,78,44.0,36.82,3.21,128,0\n"
    rows = parse_csv_text(text)
    assert len(rows) == 1
    assert rows[0]["uv"] == 3.21


def test_reading_to_app_row():
    row = parse_serial_line("2026-12-21T10:15:00,78,44.0,36.82,3.21,128,1")
    app_row = reading_to_app_row(row, "arduino")
    assert app_row["Heart Rate"] == 78.0
    assert app_row["source"] == "arduino"
    assert app_row["device_alert"] == 1


def test_demo_reading_is_labelled():
    reading = simulate_real_reading()
    assert reading["source"] == "demo_real_format"
    assert 55 <= reading["Heart Rate"] <= 112


def test_extract_symptom_scores():
    result = extract_symptom_scores("My joints hurt severely and I am very tired, no rash")
    assert result["scores"]["joint_pain"] >= 7
    assert result["scores"]["fatigue"] >= 7
    assert result["scores"]["skin_symptoms"] == 0


def test_urgent_phrase_detection():
    assert extract_symptom_scores("I have chest pain")["urgent"] is True


def test_generate_recommendation():
    reply = generate_recommendation(
        transcript="joint pain 8/10",
        latest={"Heart Rate": 105, "HRV": 30},
        monitoring_result={"alerts": [{"category": "Heart rate"}]},
        due_meds=[{"name": "Med A"}],
    )
    assert reply["urgency"] == "routine"
    assert any("joint pain" in item for item in reply["recommendations"])
    assert any("Med A" in item for item in reply["recommendations"])


def test_format_reply():
    reply = {
        "summary": "Summary",
        "recommendations": ["Rest", "Log symptoms"],
        "safety_note": "Not a diagnosis.",
    }
    text = format_reply(reply)
    assert "Summary" in text
    assert "- Rest" in text
    assert "Not a diagnosis." in text


def test_database_tracks_source_and_assistant_reply():
    original_path = db.DB_PATH
    with NamedTemporaryFile(suffix=".db", delete=False) as temporary:
        path = Path(temporary.name)
    try:
        db.DB_PATH = path
        db.initialize_database()
        db.save_reading(
            {
                "Time": "2026-12-21T10:15:00",
                "Heart Rate": 78,
                "HRV": 44,
                "Temperature": 36.82,
                "UV": 3.21,
                "Activity": 128,
            },
            source="arduino",
            device_alert=1,
        )
        db.save_symptom(4, 2, 1, "note", "voice text", "assistant text")
        reading = db.get_readings()[0]
        symptom = db.get_symptoms()[0]
        assert reading["source"] == "arduino"
        assert reading["device_alert"] == 1
        assert symptom["assistant_reply"] == "assistant text"
    finally:
        db.DB_PATH = original_path
        path.unlink(missing_ok=True)


if __name__ == "__main__":
    test_parse_serial_line()
    test_header_is_ignored()
    test_parse_csv_text()
    test_reading_to_app_row()
    test_demo_reading_is_labelled()
    test_extract_symptom_scores()
    test_urgent_phrase_detection()
    test_generate_recommendation()
    test_format_reply()
    test_database_tracks_source_and_assistant_reply()
    print("All serial and voice assistant tests passed!")
