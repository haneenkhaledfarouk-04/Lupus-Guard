
from monitoring.uv_analysis import analyze_uv


def test_low_uv():
    assert analyze_uv(2)["category"] == "Low"


def test_moderate_uv():
    assert analyze_uv(4)["category"] == "Moderate"


def test_high_uv():
    assert analyze_uv(7)["category"] == "High"


def test_extreme_uv():
    assert analyze_uv(12)["category"] == "Extreme"


def test_invalid_uv():
    assert analyze_uv(25)["level"] == "invalid"


if __name__ == "__main__":
    test_low_uv()
    test_moderate_uv()
    test_high_uv()
    test_extreme_uv()
    test_invalid_uv()

    print("All UV analysis tests passed!")
