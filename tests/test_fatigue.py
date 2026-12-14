
import unittest

from monitoring.fatigue_analysis import (
    analyze_fatigue,
    analyze_activity_patterns
)


class TestFatigueAnalysis(unittest.TestCase):

    def test_empty_symptoms(self):
        result = analyze_fatigue([])
        self.assertIsNone(result["average_fatigue"])

    def test_fatigue_average(self):
        symptoms = [
            {"fatigue": 4},
            {"fatigue": 6},
            {"fatigue": 8}
        ]
        result = analyze_fatigue(symptoms)
        self.assertEqual(result["average_fatigue"], 6)

    def test_increasing_fatigue(self):
        symptoms = [
            {"fatigue": 3},
            {"fatigue": 4},
            {"fatigue": 7}
        ]
        result = analyze_fatigue(symptoms)
        self.assertEqual(result["trend"], "Increasing")

    def test_activity_patterns(self):
        readings = [
            {"activity": 0},
            {"activity": 10},
            {"activity": 20},
            {"activity": 0}
        ]
        result = analyze_activity_patterns(readings)

        self.assertEqual(result["average_activity"], 7.5)
        self.assertEqual(result["low_activity_readings"], 2)

    def test_empty_activity(self):
        result = analyze_activity_patterns([])
        self.assertIsNone(result["average_activity"])


if __name__ == "__main__":
    unittest.main()
